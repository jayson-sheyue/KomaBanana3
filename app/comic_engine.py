import os
import asyncio
import io
import math
import base64
import logging
import json
import re
import hashlib
from pathlib import Path
from typing import Dict, Any, List, Optional, Tuple
from PIL import Image, ImageDraw, ImageFont, ImageOps, ImageStat
import httpx
from .models import (
    ComicGenerateRequest, ComicGenerateResponse, CharacterRef,
    TurnaroundRequest, TurnaroundResponse,
    PanelGenerateRequest, PanelGenerateResponse, ComicComposeRequest, PanelScript,
)
from .script_engine import STYLE_DESCRIPTIONS, MONOCHROME_STYLES
from .wardrobe import wardrobe_prompt, character_appears, spatial_context_prompt
from .character_labels import verbatim_character_prompt

logger = logging.getLogger(__name__)

def comic_geometry(req):
    count = len(req.panels)
    columns, rows = (1, count) if req.layout == 'vertical' else {4:(2,2),6:(2,3),8:(2,4),12:(3,4)}[count]
    ratio = req.aspect_ratio or ('9:16' if req.layout == 'vertical' or count == 8 else '1:1' if count == 4 else '3:4')
    return columns, rows, ratio


def _has_non_ascii(text: str) -> bool:
    return any(ord(ch) > 127 for ch in (text or ""))


def _neutralize_monochrome_hues(text: str) -> str:
    """Replace stray clothing/prop color hues with neutral tonal terms when B&W style is active."""
    cleaned = re.sub(r'\b(?:dark\s+)?navy(?:\s+blue)?\b', 'dark', text, flags=re.I)
    cleaned = re.sub(r'\bmahogany\b', 'dark wood', cleaned, flags=re.I)
    cleaned = re.sub(r'\bblue\s+(document|folder|suit|shirt|tie|sky)\b', r'dark \1', cleaned, flags=re.I)
    cleaned = re.sub(r'\bbrown\s+(wood|table|desk|suit|leather)\b', r'dark \1', cleaned, flags=re.I)
    return re.sub(r'\s{2,}', ' ', cleaned).strip()


def _sanitize_photo_anchored_scene(scene: str) -> str:
    """Strip bone-sharpening, forehead-covering bangs, or anime face clichés when preserving a photo/turnaround likeness."""
    cleaned = re.sub(r'\b(?:clean\s+)?(?:realistic\s+)?(?:manga|anime)\s+(?:ink\s+)?style\b[,.]?\s*', '', scene, flags=re.I)
    cleaned = re.sub(r'\bsharp\s+(?:facial\s+)?contours?\b[,.]?\s*', '', cleaned, flags=re.I)
    cleaned = re.sub(r'\b(?:sharp|chiseled|angular|pointed|v-shaped)\s+(jaw(?:line)?|chin|cheekbones?)\b', r'\1', cleaned, flags=re.I)
    cleaned = re.sub(r'\b(?:sharp|piercing)\s+(gaze|eyes|look)\b', r'calm focused \1', cleaned, flags=re.I)
    cleaned = re.sub(r'\bgaze\s+sharp\b', 'gaze calm and focused', cleaned, flags=re.I)
    cleaned = re.sub(r'\bsardonic\b', 'subtle confident', cleaned, flags=re.I)
    cleaned = re.sub(r'\bsmirk(?:\s+of\s+dark\s+humor)?\b', 'faint composed smile', cleaned, flags=re.I)
    cleaned = re.sub(r'\b(?:clings?|stuck|plastered|droops?|falls?|hanging)\s+(?:onto|to|over|across)\s+(?:his|her|their|the)\s+forehead\b', 'glistens with raindrops while keeping their exact reference hairline intact', cleaned, flags=re.I)
    cleaned = re.sub(r'\b(?:wet|damp|messy|tousled)\s+bangs\b', 'damp hair keeping their exact reference hairline', cleaned, flags=re.I)
    return re.sub(r'\s{2,}', ' ', cleaned).strip(' ,')


def _decode_reference_image(raw_b64: str, label: str) -> tuple[bytes, str]:
    """Decode base64/data-URL image bytes cleanly or raise ValueError."""
    if not raw_b64 or not raw_b64.strip():
        raise ValueError(f'Missing reference photo for {label}.')
    mime_type = "image/jpeg"
    payload = raw_b64.strip()
    if "," in payload:
        mime_type = payload.split(";", 1)[0].removeprefix("data:") or "image/jpeg"
        payload = payload.split(",", 1)[1]
    try:
        img_bytes = base64.b64decode(payload, validate=True)
        if not img_bytes:
            raise ValueError('Empty photo')
        return img_bytes, mime_type
    except Exception:
        raise ValueError(f'Could not decode reference photo for {label}; please upload a PNG, JPEG, WebP or GIF photo.') from None


def _translate_fields(
    to_translate: Dict[str, str],
    api_key: str,
    platform: str,
    project_id: Optional[str],
    location: str,
    text_model: Optional[str],
    style: str = "",
    ref_hints: Optional[List[str]] = None,
) -> Dict[str, str]:
    """Translate Chinese/non-ASCII visual fields to English using the configured text model."""
    if not to_translate:
        return {}
    client = None
    try:
        from .client_factory import create_genai_client
        from google.genai import types

        client, _ = create_genai_client(
            api_key=api_key,
            platform=platform,
            project=project_id,
            location=location or "global",
        )
        ref_guide = (
            f"- Known character reference tags: {', '.join(ref_hints)}. Whenever one of these characters appears in a `panel_*_scene`, always place their `[Ref N]` tag right after their name (e.g., `Wang Peng [Ref 1]`).\n"
            if ref_hints
            else ""
        )
        monochrome_guide = (
            "- Monochrome B&W rule: The target comic is strictly black-and-white ink with zero color. Never introduce color hue adjectives (no 'navy', 'blue', 'brown', 'red', 'green', 'yellow', 'golden'); translate dark or warm hues into neutral tonal terms (e.g., 'dark suit', 'dark wood table', 'crisp white shirt').\n"
            if style in MONOCHROME_STYLES
            else ""
        )
        prompt = (
            "Translate each visual field below into concise, natural English for a comic image generation model.\n"
            "- For `char_*` entries: extract ONLY permanent physical appearance traits (hair style, hairline, face shape, eyes, nose, jawline, eyewear) and drop story biography, career timelines, or meta-rules.\n"
            "- For `panel_*` entries: translate framing, pose, expression, outfit, setting, and lighting faithfully while keeping proper character names recognizable (e.g., Wang Peng). Do NOT add art-style or bone/face-altering words like 'manga style', 'anime style', 'sharp jaw', 'sharp jawline', 'chiseled jaw', 'angular chin', 'sharp facial contours', 'sharp gaze', 'piercing gaze', 'smirk', or invented bangs; for rain/wet scenes, NEVER write hair clinging/drooping across the forehead (keep hair glistened with rain while preserving the reference hairline).\n"
            f"{ref_guide}{monochrome_guide}"
            "Return PURE JSON with the exact same keys and English string values.\n\n"
            + json.dumps(to_translate, ensure_ascii=False)
        )
        resp = client.models.generate_content(
            model=text_model or "gemini-2.5-flash",
            contents=[prompt],
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                temperature=0.2,
            ),
        )
        raw_text = (getattr(resp, "text", None) or "").strip()
        if raw_text.startswith("```json"):
            raw_text = raw_text[7:]
        if raw_text.endswith("```"):
            raw_text = raw_text[:-3]
        translated = json.loads(raw_text.strip())
        return translated if isinstance(translated, dict) else {}
    except Exception as exc:
        logger.warning(f"Visual prompt translation skipped due to fallback: {exc}")
        return {}
    finally:
        if client is not None:
            client.close()


def _translate_visuals_to_english(req: ComicGenerateRequest, api_key: str) -> ComicGenerateRequest:
    """Translate Chinese/non-ASCII visual descriptions to concise English while leaving dialogue verbatim."""
    to_translate: Dict[str, str] = {}
    for char in req.characters:
        if char.role_description.strip() and not char.role_description_en.strip() and _has_non_ascii(char.role_description):
            to_translate[f"char_{char.id}"] = char.role_description.strip()
    for panel in req.panels:
        if panel.scene_description.strip() and not panel.scene_description_en.strip() and _has_non_ascii(panel.scene_description):
            to_translate[f"panel_{panel.panel_number}_scene"] = panel.scene_description.strip()
        if panel.shot_type.strip() and not panel.shot_type_en.strip() and _has_non_ascii(panel.shot_type):
            to_translate[f"panel_{panel.panel_number}_shot"] = panel.shot_type.strip()

    if not to_translate:
        return req

    ref_hints = []
    ref_num = 0
    for char in req.characters:
        if char.image_base64:
            ref_num += 1
            ref_hints.append(f"{char.name} -> [Ref {ref_num}]")

    translated = _translate_fields(
        to_translate=to_translate,
        api_key=api_key,
        platform=req.platform,
        project_id=req.project_id,
        location=req.location or "global",
        text_model=req.text_model,
        style=req.style,
        ref_hints=ref_hints,
    )
    if not translated:
        return req

    updated = req.model_copy(deep=True)
    for char in updated.characters:
        val = translated.get(f"char_{char.id}")
        if isinstance(val, str) and val.strip():
            char.role_description_en = val.strip()
    for panel in updated.panels:
        scene_val = translated.get(f"panel_{panel.panel_number}_scene")
        if isinstance(scene_val, str) and scene_val.strip():
            panel.scene_description_en = scene_val.strip()
        shot_val = translated.get(f"panel_{panel.panel_number}_shot")
        if isinstance(shot_val, str) and shot_val.strip():
            panel.shot_type_en = shot_val.strip()
    return updated


def _color_mode_prompt(monochrome: bool) -> str:
    return (
        '\nColor Mode: STRICT HIGH-CONTRAST BLACK-AND-WHITE MONOCHROME ONLY — bold solid pitch-black ink fills for dark hair and dark clothing, crisp black linework, rich deep shadows, and light halftone dots only for subtle skin/neck shading on pure white paper. Reference images may be full color: convert dark tones cleanly to solid deep black ink (NEVER wash dark hair out into pale gray checkerboard screentones). ZERO flesh tints, ZERO chromatic washes, ZERO colored accents.'
        if monochrome
        else ''
    )


def _likeness_prompt(multi_panel: bool = True) -> str:
    scope_note = (
        ' If a Reference Image is a multi-angle turnaround sheet (front, three-quarter, and side profile), synthesize all visible angles to hold consistent anatomy across camera angles without reproducing the turnaround layout.'
        if multi_panel
        else ' If a Reference Image is a multi-angle turnaround sheet (front, 3/4, and side profile), use whichever angle matches the camera direction to copy face geometry accurately without reproducing the turnaround grid.'
    )
    return (
        "\nPortrait Likeness: Treat each [Ref N] as a distinct, persistent identity, not an inspiration for casting a similar-looking person. Copy the reference's actual skull proportions, cheek fullness, hairline/forehead visibility, eyebrow shape, eye size and eyelid structure, nose contour, and natural jawline/chin shape. If [Face N] is supplied, it is the primary face identity for that same [Ref N]; the full reference supplies hairstyle, costume, body and other views."
        + scope_note
        + " A stylized reference already defines the character's face design: preserve its apparent age, proportions and degree of stylization instead of redesigning it into a younger, prettier or generic comic protagonist. Art-style directions control medium, color and shading, never recast the face. Expression changes only local muscle movement; it must not replace the skull, nose, eyelids or hair silhouette. Never blend facial features between different character IDs. Multiple views of one reference are ONE actor, not extra people."
        + " Never invent unprompted bangs, droop wet hair strands across an open or side-parted forehead during rain, force a pointy anime/manhua V-chin, turn eyebrows into arched blades, or swap faces into a generic urban webcomic template during smirks, shock, or dramatic chiaroscuro lighting."
    )


def _character_identity_line(char: CharacterRef, number: int) -> str:
    desc = (char.role_description_en or char.role_description).strip()
    face = f' [Face {number}] is the approved primary face; [Ref {number}] supplies the full appearance and other angles.' if char.face_image_base64 else ''
    return (f'- [Ref {number}] {char.name} (character_id={json.dumps(char.id, ensure_ascii=False)})'
            + (f': {desc}' if desc else '')
            + (f'. Reference Image {number} ([Ref {number}]) anchors this identity' if not char.face_image_base64 else '')
            + '. Preserve this exact individual, facial geometry, apparent age and hairline in every shot.' + face)


def _match_panel_characters(panel: PanelScript, characters: List[CharacterRef], ref_by_id: Dict[str, int]) -> List[CharacterRef]:
    matched = []
    for char in characters:
        if char.id not in ref_by_id:
            continue
        if character_appears(panel, char, ref_by_id[char.id]):
            matched.append(char)
    return matched


def _attach_character_refs(contents: List[Any], characters: List[CharacterRef], style: str, types: Any) -> List[Dict[str, Any]]:
    if sum(1 + bool(char.face_image_base64) for char in characters if char.image_base64) > 14:
        raise ValueError('This request exceeds 14 reference images. Reduce the cast or use full references without extra face crops.')
    manifest = []
    reference_number = 0
    for idx, char in enumerate(characters, 1):
        if not char.image_base64:
            continue
        img_bytes, mime_type = _decode_reference_image(char.image_base64, char.name)
        reference_number += 1
        if char.face_image_base64:
            face_bytes, face_mime = _decode_reference_image(char.face_image_base64, f'{char.name} face anchor')
            contents.append(f'[Face {reference_number}] ({char.name}, character_id={json.dumps(char.id, ensure_ascii=False)}) — approved PRIMARY FACE identity for [Ref {reference_number}]. Copy its face proportions, age, eyes, nose, jaw and hairline. This is the SAME individual as the next full reference, never another actor:')
            contents.append(types.Part.from_bytes(data=face_bytes, mime_type=face_mime))
            manifest.append(dict(kind='identity', character_id=char.id, character_name=char.name, reference_number=reference_number, usage='primary_face', image_sha256=hashlib.sha256(face_bytes).hexdigest()))
        monochrome_ref = (
            '; render in bold high-contrast black ink with solid pitch-black dark fills ONLY (no color)'
            if style in MONOCHROME_STYLES
            else ''
        )
        contents.append(
            f"[Ref {reference_number}] ({char.name}) — Reference Image {reference_number} for {char.name} "
            f"(preserve exact facial structure, hairline, eyes, nose, and jawline across front, three-quarter, and side-profile views{monochrome_ref}):"
        )
        contents.append(types.Part.from_bytes(data=img_bytes, mime_type=mime_type))
        manifest.append(dict(kind='character', character_id=char.id, character_name=char.name, reference_number=reference_number, usage='appearance' if char.face_image_base64 else 'identity_and_appearance', image_sha256=hashlib.sha256(img_bytes).hexdigest()))
        logger.info(f"Attached character reference {idx} ({char.name})")
    return manifest


def _extract_generated_bytes(gen_resp: Any) -> Tuple[bytes, str]:
    for candidate in getattr(gen_resp, "candidates", []) or []:
        content = getattr(candidate, "content", None)
        if content and hasattr(content, "parts"):
            for part in content.parts:
                inline_data = getattr(part, "inline_data", None)
                if inline_data and getattr(inline_data, "data", None):
                    return inline_data.data, getattr(inline_data, "mime_type", "image/png") or "image/png"
    raise RuntimeError("The image model returned no image. Check the selected model and content response.")


async def _call_gemini_image(
    client: Any,
    target_model: str,
    contents: List[Any],
    aspect_ratio: str,
    types: Any,
    has_photos: bool = False,
) -> Tuple[bytes, str]:
    gen_resp = await asyncio.to_thread(
        client.models.generate_content,
        model=target_model,
        contents=contents,
        config=types.GenerateContentConfig(
            response_modalities=["IMAGE", "TEXT"],
            image_config=types.ImageConfig(aspect_ratio=aspect_ratio),
        ),
    )
    return _extract_generated_bytes(gen_resp)


def _normalize_jpeg_data_url(raw_bytes: bytes, quality: int = 92) -> str:
    """Decode generated artwork, normalize EXIF, and encode compact high-quality JPEG data URL."""
    with Image.open(io.BytesIO(raw_bytes)) as img:
        normalized = ImageOps.exif_transpose(img)
        if normalized.mode in ("RGBA", "LA") or (normalized.mode == "P" and "transparency" in normalized.info):
            bg = Image.new("RGB", normalized.size, (255, 255, 255))
            rgba = normalized.convert("RGBA")
            bg.paste(rgba, mask=rgba.split()[-1])
            rgb = bg
        else:
            rgb = normalized.convert("RGB")
        buf = io.BytesIO()
        rgb.save(buf, format="JPEG", quality=quality, optimize=True)
        return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode("utf-8")


def build_comic_prompt(req: ComicGenerateRequest) -> str:
    """Build a focused, concise English visual prompt for the current episode only."""
    style_desc = STYLE_DESCRIPTIONS.get(req.style, STYLE_DESCRIPTIONS['manga_bw'])
    count = len(req.panels)
    columns, rows, _ = comic_geometry(req)
    layout_desc = f'EXACTLY {count} panels arranged in {columns} columns and {rows} rows (read left-to-right within each row, then top-to-bottom), separated by clean gutters.'

    char_notes = []
    image_index = 0
    ref_by_id = {}
    ref_by_name = {}
    for i, char in enumerate(req.characters, 1):
        desc = (char.role_description_en or char.role_description).strip()
        desc_part = f': {desc}' if desc else ''
        if char.image_base64:
            image_index += 1
            ref_by_id[char.id] = image_index
            ref_by_name[char.name] = image_index
            char_notes.append(_character_identity_line(char, image_index))
        else:
            char_notes.append(f"- Character {i} ({char.name}){desc_part}.")
    char_section = '\n'.join(char_notes) or '- Maintain consistent character appearance across all panels.'
    has_photos = image_index > 0
    monochrome = req.style in MONOCHROME_STYLES
    color_mode_line = _color_mode_prompt(monochrome)
    likeness_line = _likeness_prompt(multi_panel=True) if has_photos else ''
    wardrobe = wardrobe_prompt(req.panels, req.characters)
    if has_photos:
        wardrobe = _sanitize_photo_anchored_scene(wardrobe)
    if monochrome:
        wardrobe = _neutralize_monochrome_hues(wardrobe)

    presentations = {
        'speech': 'speech balloon with tail pointing to',
        'thought': 'cloud thought balloon with bubble trail pointing to',
        'whisper': 'soft dashed whisper balloon pointing to',
        'shout': 'jagged shout balloon pointing to',
    }
    sfx_lang = 'Simplified Chinese' if req.language == 'zh' else 'English'

    panel_texts = []
    for panel in req.panels:
        shot = (panel.shot_type_en or panel.shot_type or 'Medium Shot').strip()
        scene = (panel.scene_description_en or panel.scene_description).strip()
        if has_photos:
            scene = _sanitize_photo_anchored_scene(scene)
        if monochrome:
            scene = _neutralize_monochrome_hues(scene)
        lines = [f'Panel {panel.panel_number} ({shot}): {scene}', wardrobe, verbatim_character_prompt(panel, req.characters)]
        matched_chars = _match_panel_characters(panel, req.characters, ref_by_id)
        if matched_chars:
            bindings = '; '.join(f'{c.name} = [Ref {ref_by_id[c.id]}]' for c in matched_chars)
            lines.append(f'  - Cast in this panel: {bindings}')
        visible_bubbles = [bubble for bubble in panel.bubbles if bubble.text.strip()]
        if visible_bubbles:
            for bubble in visible_bubbles:
                speaker = (bubble.speaker or '').strip()
                if speaker in ref_by_name:
                    target = f'{speaker} [Ref {ref_by_name[speaker]}]'
                else:
                    target = speaker or 'the speaking character'
                lines.append(f'  - {presentations[bubble.kind]} {target}: {json.dumps(bubble.text, ensure_ascii=False)}')
        else:
            lines.append('  - Silent panel (no dialogue balloons).')
        if req.sound_effect_mode == 'auto':
            effect = re.sub(r'^\s*(?:拟声词|音效|SFX|sound effect)\s*[：:]\s*', '', panel.sound_effect or '', flags=re.I).strip()
            if effect and effect.lower() not in ('none', 'null', '无'):
                lines.append(f'  - Sound effect ({sfx_lang}): {json.dumps(effect, ensure_ascii=False)}')
        panel_texts.append('\n'.join(lines))

    sfx_rule = (
        f'- Keep sound effects sparse in {sfx_lang}; omit them in quiet panels.'
        if req.sound_effect_mode == 'auto'
        else '- Do not draw any sound-effect lettering or onomatopoeia.'
    )

    monochrome_guideline = (
        '\n- STRICT ACHROMATIC MONOCHROME: pure black ink, neutral gray screentones, and pure white paper ONLY across every panel — ZERO color wash or tinted skin/suits/skies.'
        if monochrome
        else ''
    )

    return f'''Illustrate a single cohesive {count}-panel comic page.
Layout: {layout_desc}
Art style: {style_desc}.{color_mode_line}{likeness_line}

Characters in this episode:
{char_section}

Panels:
{chr(10).join(panel_texts)}

Guidelines:
- Keep every character's facial identity, hairstyle, and glasses faithful to their Reference Image across all {count} panels.
- Print each balloon's quoted text verbatim in its original language without adding speaker names, colons, or type labels.
- Do not print panel numbers, camera directions, titles, publisher logos, corner watermarks, or invented extra dialogue.
{sfx_rule}{monochrome_guideline}'''.strip()


def generate_svg_preview_comic(req: ComicGenerateRequest) -> str:
    """Offline layout preview; final artwork is produced only by the image model."""
    columns, rows, _ = comic_geometry(req)
    width, panel_h, header_h, gutter = 900, 340, 56, 16
    total_h = header_h + rows * panel_h + (rows + 1) * gutter
    img = Image.new('RGB', (width, total_h), (250,248,245))
    draw = ImageDraw.Draw(img)
    try:
        font = ImageFont.truetype('/System/Library/Fonts/PingFang.ttc', 18)
    except OSError:
        font = ImageFont.load_default(size=18)
    draw.rectangle((0,0,width,header_h),fill=(28,25,23))
    draw.text((20,16),f'LAYOUT PREVIEW / {len(req.panels)} PANELS / NO IMAGE MODEL CALL',font=font,fill='white')
    panel_w = (width - (columns + 1) * gutter) // columns
    colors = [(241,245,249),(254,243,199),(254,226,226),(236,253,245)]
    for index, panel in enumerate(req.panels):
        left = gutter + (index % columns) * (panel_w + gutter)
        top = header_h + gutter + (index // columns) * (panel_h + gutter)
        right, bottom = left + panel_w, top + panel_h
        draw.rectangle((left,top,right,bottom),fill=colors[index%4],outline=(28,25,23),width=2)
        # A schematic actor keeps routing visible without printing their name.
        actor_x, actor_y = left + panel_w//2, top + 105
        draw.ellipse((actor_x-22,actor_y-22,actor_x+22,actor_y+22),fill='white',outline='#81796c',width=2)
        draw.line((actor_x,actor_y+22,actor_x,actor_y+85),fill='#81796c',width=3)
        draw.line((actor_x-32,actor_y+50,actor_x+32,actor_y+50),fill='#81796c',width=3)
        bubbles = [b for b in panel.bubbles if b.text.strip()][:6]
        for bubble_index, bubble in enumerate(bubbles):
            bh = min(56, (panel_h-185-3*max(len(bubbles)-1,0))//max(len(bubbles),1))
            x1, y1 = left+10, top+175+bubble_index*(bh+3)
            x2, y2 = right-10, min(bottom-10,y1+bh)
            if bubble.kind == 'thought':
                draw.ellipse((x1,y1,x2,y2),fill='white',outline='#111',width=2)
                for offset,radius in ((8,3),(18,4),(30,5)):
                    draw.ellipse((actor_x-radius,y1-offset-radius,actor_x+radius,y1-offset+radius),fill='white',outline='#111')
            else:
                draw.rounded_rectangle((x1,y1,x2,y2),radius=10 if bubble.kind != 'shout' else 2,fill='white',outline='#111',width=2)
                draw.polygon(((x1+14,y1),(actor_x,actor_y+25),(x1+32,y1)),fill='white',outline='#111')
            max_chars = max(4,(panel_w-40)//18)
            draw.text((x1+9,y1+5),bubble.text[:max_chars]+('…' if len(bubble.text)>max_chars else ''),font=font,fill='#111')
    buffered = io.BytesIO()
    img.save(buffered,format='PNG')
    return 'data:image/png;base64,' + base64.b64encode(buffered.getvalue()).decode('utf-8')


async def generate_comic_image(req: ComicGenerateRequest) -> ComicGenerateResponse:
    """Executes the comic generation call to Gemini / Nano Banana 3 or produces a preview."""
    api_key = req.api_key or os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")
    if 'imagen' in (req.model or '').lower() and any(c.image_base64 for c in req.characters):
        raise ValueError('Character reference photos require a Gemini image model; the current Imagen generation flow cannot use them.')

    # If API key is present, translate Chinese visual descriptions to English and call Gemini Image
    if api_key:
        client = None
        try:
            from google.genai import types

            prepared_req = await asyncio.to_thread(_translate_visuals_to_english, req, api_key)
            master_prompt = build_comic_prompt(prepared_req)
            logger.info(f"Connecting to Gemini Image generation with model={prepared_req.model}")

            # Attach ONLY this episode's character photos (no previous pages / style / design crops)
            contents: List[Any] = [master_prompt]
            reference_manifest = _attach_character_refs(contents, prepared_req.characters, prepared_req.style, types)

            # Strategy 1: google.genai Client with generate_content or generate_images
            from .client_factory import create_genai_client
            client, mode = create_genai_client(
                api_key=api_key,
                platform=prepared_req.platform,
                project=prepared_req.project_id,
                location=prepared_req.location or "global"
            )
            target_model = prepared_req.model or "gemini-2.5-flash-image"

            # Check if model supports generate_images (like Imagen 3) or multimodal generate_content
            if "imagen" in target_model.lower():
                gen_resp = await asyncio.to_thread(client.models.generate_images,
                    model=target_model,
                    prompt=master_prompt,
                    config=types.GenerateImagesConfig(
                        number_of_images=1,
                        output_mime_type="image/png",
                        aspect_ratio=comic_geometry(prepared_req)[2]
                    )
                )
                if gen_resp.generated_images:
                    raw_bytes = gen_resp.generated_images[0].image.image_bytes
                    b64_data = base64.b64encode(raw_bytes).decode("utf-8")
                    return ComicGenerateResponse(
                        status="success",
                        image_url=f"data:image/png;base64,{b64_data}",
                        revised_prompt=master_prompt,
                        panels_meta=[p.model_dump() for p in prepared_req.panels]
                    )
                raise RuntimeError("The image model returned no image. Check the selected model and content response.")
            else:
                raw_bytes, mime = await _call_gemini_image(
                    client,
                    target_model,
                    contents,
                    comic_geometry(prepared_req)[2],
                    types,
                    has_photos=bool(reference_manifest),
                )
                b64_data = base64.b64encode(raw_bytes).decode("utf-8")
                return ComicGenerateResponse(
                    status="success",
                    image_url=f"data:{mime};base64,{b64_data}",
                    revised_prompt=master_prompt,
                    panels_meta=[p.model_dump() for p in prepared_req.panels],
                    reference_manifest=reference_manifest,
                )
        except Exception as e:
            raise RuntimeError(str(e).replace(api_key, "[REDACTED]")) from None
        finally:
            if client is not None:
                client.close()

    # If no API key provided, generate graphic storyboard sheet
    master_prompt = build_comic_prompt(req)
    preview_url = generate_svg_preview_comic(req)
    return ComicGenerateResponse(
        status="demo_preview",
        image_url=preview_url,
        revised_prompt=f"[Demo Storyboard Mode - Configure API key in Settings for full Nano Banana 3 rendering]\n\n{master_prompt}",
        panels_meta=[p.model_dump() for p in req.panels]
    )


TURNAROUND_AGE_STAGES = {
    "same": ("same age as Reference Image 1", ""),
    "child": (
        "Childhood stage (~8–10 years old)",
        "Perform photorealistic biological de-aging on the EXACT SAME individual from Reference Image 1 to ~8–10 years old (rendered in realistic graphic-novel ink): smooth unlined child skin, naturally fuller child cheeks, slightly shorter mid-face and simpler everyday kids collar — while strictly matching Reference Image 1's actual eye size and eyelid type (NEVER inflate into generic big anime eyes), eyebrow shape, nose shape, mouth proportions, and hair silhouette/forehead visibility (keep bangs only if present in Reference Image 1 or notes; never invent messy bangs over an uncovered forehead).",
    ),
    "teen": (
        "Adolescent / Student age (~15–17 years old)",
        "Start directly from Reference Image 1's exact face and adjust ONLY biological age to ~15–17 years old — imagine a crisp, unretouched real photo of THIS exact person at age 16 converted into high-contrast black ink (NEVER swap them into a Japanese anime/manga schoolboy trope):\n"
        "  * FEATURE LOCK (1:1 FROM REFERENCE IMAGE 1): exact eye size, slant, and eyelid structure (whether monolid, hooded, or double-lid — NEVER enlarge eyes), exact eyebrow thickness and angle (NEVER convert into thick sword brows), exact nose contour, exact mouth proportions, and the SAME face width-to-height ratio and chin contour (NEVER sharpen into a V-chin).\n"
        "  * HAIRLINE, FOREHEAD & INK DARKNESS RULE: copy Reference Image 1's actual forehead visibility, hairline, parting/bangs pattern (never drop unrequested spiky bangs over an uncovered forehead), AND preserve the hair's darkness from Reference Image 1 in SOLID PITCH-BLACK INK (with crisp white rim/strand highlights — NEVER wash black hair into pale gray screentone).\n"
        "  * AGE & ATTIRE CHANGE ONLY: smooth out adult under-eye creases and faint nasolabial lines, keep neck/shoulders subtly leaner, and dress in simple contemporary open-collar casual shirt or zip-up jacket (or attire from notes; NEVER default to a Japanese standing-collar gakuran uniform unless notes ask for one).",
    ),
    "young_adult": (
        "Young Adult / Early Career stage (~20–24 years old)",
        "Adjust the EXACT SAME person from Reference Image 1 cleanly into their early twenties (~20–24 years old): remove subtle mature facial lines for firmer early-twenties skin while preserving Reference Image 1's exact face width, hairline/forehead visibility, hair silhouette, eye/eyelid structure, brows, nose, and jawline contour 1:1 — never impose generic bangs or an idol V-chin.",
    ),
    "mature": (
        "Mature Prime Adult stage (~32–42 years old)",
        "Present the EXACT SAME person at their composed mature adult prime (~32–42 years old), preserving every feature, hairline, hair texture, eye/eyelid structure, brow, nose, and natural jawline/chin shape directly from Reference Image 1.",
    ),
    "elder": (
        "Middle-to-Senior stage (~55–65 years old)",
        "Naturally age the EXACT SAME person from Reference Image 1 to ~55–65 years old: authentic laugh/forehead expression lines and subtle graying at temples while keeping their exact bone structure, hairline pattern, eye aperture, nose, and jawline unchanged.",
    ),
}


def build_turnaround_prompt(req: TurnaroundRequest, custom_notes_en: str = "") -> str:
    """Build a crisp 3-view (front, 45-deg 3/4, pure side profile) character turnaround sheet prompt."""
    style_desc = STYLE_DESCRIPTIONS.get(req.style, STYLE_DESCRIPTIONS['realistic_bw'])
    monochrome = req.style in MONOCHROME_STYLES
    desc = (req.role_description_en or req.role_description).strip()
    extra_note = (custom_notes_en or req.custom_notes).strip()
    desc_parts = [part for part in (desc, extra_note) if part]
    desc_part = f" Additional traits/attire: {'; '.join(desc_parts)}." if desc_parts else ""

    stage_key = (req.age_stage or "same").strip()
    stage_label, stage_guidance = TURNAROUND_AGE_STAGES.get(
        stage_key,
        (f"Target life stage: {stage_key}", f"Adapt the SAME person cleanly to life stage '{stage_key}' while copying Reference Image 1's actual eye structure, brow, nose, jawline width, and hair/forehead visibility without idol/anime beautification."),
    )
    age_section = f"\nTarget Age / Stage: {stage_label}."
    if stage_guidance:
        age_section += f"\nAge Transformation Rule:\n{stage_guidance}"

    outfit_rule = (
        "- Keep lighting, core facial geometry, hairline/bangs pattern, glasses/eyewear (if any in Reference Image 1 or traits), and age-appropriate attire consistent across all three views."
        if stage_key != "same" or extra_note
        else "- Keep lighting, hairstyle, glasses/eyewear (if any in Reference Image 1 or traits), and neutral contemporary collar/jacket consistent across all three views."
    )
    color_rule = (
        "\nColor Mode: STRICT HIGH-CONTRAST BLACK-AND-WHITE MONOCHROME ONLY — bold solid pitch-black ink fills for dark hair and dark clothing (matching realistic ink comic pages, with crisp white strand/edge highlights), crisp black ink outlines, and light halftone dots ONLY for subtle facial/neck shadows on a pure white background. Convert dark tones from Reference Image 1 into rich solid black ink rather than pale gray checkerboard washes; ZERO color tints or skin tones."
        if monochrome
        else ""
    )
    return f'''Create a clean, unlabelled horizontal 3-view character turnaround model sheet for comic production on a pure solid white background.
Art style: {style_desc}.{color_rule}
Subject: Character "{req.character_name}" faithfully matching Reference Image 1.{age_section}{desc_part}

Arrange EXACTLY three bust-up (head and shoulders) views cleanly spaced side-by-side from left to right on a plain pure white background:
1. Left: Direct straight-on front view portrait (face level, neutral calm expression, strictly matching Reference Image 1's actual eye size/eyelids, brow shape, nose contour, mouth shape, face width, jawline/chin contour, and hair/forehead geometry).
2. Center: Three-quarter (45-degree) angle portrait turning gently right (identical individual facial proportions, brow, nose bridge, cheek contour, hair silhouette, and calm neutral expression).
3. Right: Pure 90-degree side profile portrait facing right (accurately projecting the same individual's forehead slope, hairline, nose bridge/tip contour, lip profile, chin shape, ear, and jawline depth).

Strict rules:
- Preserve unmistakable individual resemblance to Reference Image 1 across all three angles (treat every view as an ink portrait of THIS real face, NEVER impose generic handsome/pretty anime proportions, oversized eyes, thick arched sword brows, unrequested V-chins, or unrequested bangs).
{outfit_rule}
- NO panel boxes, NO dividing frames, NO text labels, NO titles, NO dimension arrows, NO speech balloons, and NO watermarks.'''.strip()


def _demo_turnaround_preview(name: str) -> str:
    """Offline 3-view placeholder sheet when no API key is configured."""
    width, height = 960, 540
    img = Image.new('RGB', (width, height), (255, 255, 255))
    draw = ImageDraw.Draw(img)
    try:
        font = ImageFont.truetype('/System/Library/Fonts/PingFang.ttc', 18)
    except OSError:
        font = ImageFont.load_default(size=18)
    draw.text((28, 20), f'3-VIEW TURNAROUND PREVIEW / {name} (NO API KEY)', font=font, fill='#111')
    labels = ['FRONT 0°', '3/4 VIEW 45°', 'PROFILE 90°']
    for idx, label in enumerate(labels):
        cx = 175 + idx * 305
        cy = 250
        draw.ellipse((cx - 58, cy - 72, cx + 58, cy + 72), outline='#111', width=3)
        draw.arc((cx - 95, cy + 75, cx + 95, cy + 220), 180, 360, fill='#111', width=3)
        draw.text((cx - 55, 455), label, font=font, fill='#444')
    buf = io.BytesIO()
    img.save(buf, format='PNG')
    return 'data:image/png;base64,' + base64.b64encode(buf.getvalue()).decode('utf-8')


async def generate_character_turnaround(req: TurnaroundRequest) -> TurnaroundResponse:
    """Generate a horizontal 3-view comic reference sheet (front + 45-deg + profile) from a character photo."""
    if 'imagen' in (req.model or '').lower():
        raise ValueError('角色三视图生成需要 Gemini 多模态图像模型（当前选择的 Imagen 不支持参考图输入）。')
    img_bytes, mime_type = _decode_reference_image(req.image_base64, req.character_name or '角色')
    api_key = req.api_key or os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")

    if not api_key:
        prompt = build_turnaround_prompt(req)
        return TurnaroundResponse(
            status="demo_preview",
            image_url=_demo_turnaround_preview(req.character_name),
            revised_prompt=f"[Demo Turnaround Preview - Configure API key in Settings for Nano Banana 3 generation]\n\n{prompt}",
        )

    prepared = req.model_copy(deep=True)
    to_translate: Dict[str, str] = {}
    if prepared.role_description.strip() and not prepared.role_description_en.strip() and _has_non_ascii(prepared.role_description):
        to_translate['char_traits'] = prepared.role_description.strip()
    if prepared.custom_notes.strip() and _has_non_ascii(prepared.custom_notes):
        to_translate['custom_notes'] = prepared.custom_notes.strip()
    if prepared.age_stage not in TURNAROUND_AGE_STAGES and _has_non_ascii(prepared.age_stage):
        to_translate['age_stage'] = prepared.age_stage.strip()

    custom_notes_en = prepared.custom_notes.strip()
    if to_translate:
        translated = await asyncio.to_thread(
            _translate_fields,
            to_translate,
            api_key,
            prepared.platform,
            prepared.project_id,
            prepared.location or 'global',
            prepared.text_model,
            prepared.style,
            None,
        )
        en_traits = translated.get('char_traits')
        if isinstance(en_traits, str) and en_traits.strip():
            prepared.role_description_en = en_traits.strip()
        en_notes = translated.get('custom_notes')
        if isinstance(en_notes, str) and en_notes.strip():
            custom_notes_en = en_notes.strip()
        en_stage = translated.get('age_stage')
        if isinstance(en_stage, str) and en_stage.strip():
            prepared.age_stage = en_stage.strip()

    prompt = build_turnaround_prompt(prepared, custom_notes_en=custom_notes_en)
    from google.genai import types
    from .client_factory import create_genai_client

    client = None
    try:
        client, _ = create_genai_client(
            api_key=api_key,
            platform=prepared.platform,
            project=prepared.project_id,
            location=prepared.location or "global",
        )
        target_model = prepared.model or "gemini-2.5-flash-image"
        monochrome_note = (
            "; render in bold high-contrast black ink with solid pitch-black dark fills and subtle halftone shadows ONLY (no color)"
            if prepared.style in MONOCHROME_STYLES
            else ""
        )
        contents: List[Any] = [
            prompt,
            f"Reference Image 1 ({prepared.character_name}) — exact identity source (preserve facial structure, hairline, eyes, nose, and jawline{monochrome_note}):",
            types.Part.from_bytes(data=img_bytes, mime_type=mime_type),
        ]
        raw_bytes, mime = await _call_gemini_image(
            client,
            target_model,
            contents,
            "16:9",
            types,
            has_photos=True,
        )
        b64_data = base64.b64encode(raw_bytes).decode("utf-8")
        return TurnaroundResponse(
            status="success",
            image_url=f"data:{mime};base64,{b64_data}",
            revised_prompt=prompt,
        )
    except Exception as e:
        raise RuntimeError(str(e).replace(api_key, "[REDACTED]")) from None
    finally:
        if client is not None:
            client.close()


# =========================================================
# COMMERCIAL PANEL-BY-PANEL RENDER & PAGE COMPOSITOR
# =========================================================

def build_single_panel_prompt(req: PanelGenerateRequest) -> Tuple[str, List[CharacterRef]]:
    """Build a dedicated single-panel visual prompt, attaching only characters appearing in this panel."""
    style_desc = STYLE_DESCRIPTIONS.get(req.style, STYLE_DESCRIPTIONS['realistic_bw'])
    panel = req.panel
    monochrome = req.style in MONOCHROME_STYLES

    ref_by_id: Dict[str, int] = {}
    idx = 0
    for c in req.characters:
        if c.image_base64:
            idx += 1
            ref_by_id[c.id] = idx

    matched_chars = _match_panel_characters(panel, req.characters, ref_by_id)
    if sum(1 + bool(c.face_image_base64) for c in matched_chars) > 14:
        raise ValueError('This panel exceeds 14 reference images. Reduce its visible cast or use full references without extra face crops.')
    local_chars: List[CharacterRef] = []
    local_ref_map: Dict[str, str] = {}
    char_lines = []
    for local_i, c in enumerate(matched_chars, 1):
        local_chars.append(c)
        if c.id in ref_by_id:
            local_ref_map[f'[Ref {ref_by_id[c.id]}]'] = f'[Ref {local_i}]'
        char_lines.append(_character_identity_line(c, local_i))

    shot = (panel.shot_type_en or panel.shot_type or 'Medium Shot').strip()
    scene = (panel.scene_description_en or panel.scene_description).strip()
    if local_ref_map:
        scene = re.sub(r'\[Ref \d+\]', lambda m: local_ref_map.get(m.group(0), ''), scene)
    else:
        scene = re.sub(r'\[Ref \d+\]', '', scene)
    if local_chars:
        scene = _sanitize_photo_anchored_scene(scene)
    if monochrome:
        scene = _neutralize_monochrome_hues(scene)

    has_dialogue = any((b.text or '').strip() for b in panel.bubbles)
    headroom_rule = (
        "\n- Composition Headroom: Leave clean visual breathing room (open wall, ceiling, sky, or soft background) in the top 25% of the frame above characters' heads so speech balloons can be typeset cleanly afterwards without overlapping faces."
        if has_dialogue
        else ""
    )
    cast_section = "\n".join(char_lines) if char_lines else "- No reference portraits are needed for this shot; any incidental/background people should look ordinary and distinct."
    likeness_line = _likeness_prompt(multi_panel=False) if local_chars else ""
    color_mode_line = _color_mode_prompt(monochrome)
    visible_cast_rule = ''
    if panel.character_ids is not None:
        visible = ', '.join(f'{c.name} (id={c.id})' for c in req.characters if c.id in panel.character_ids) or 'NONE'
        visible_cast_rule = f'\n- Fixed-library actors visible in this frame: {visible}. Shared wardrobe entries and stale reference tags never add other actors. Preserve only explicitly requested temporary/background people.'
    spatial_context = spatial_context_prompt(panel, req.page_panels or [panel], req.characters)
    if local_chars and spatial_context:
        spatial_context = _sanitize_photo_anchored_scene(spatial_context)
    if monochrome and spatial_context:
        spatial_context = _neutralize_monochrome_hues(spatial_context)
    spatial_block = f"\n\n{spatial_context}" if spatial_context else ""

    wardrobe = wardrobe_prompt(req.page_panels or [panel], req.characters)
    if local_chars:
        wardrobe = _sanitize_photo_anchored_scene(wardrobe)
    if monochrome:
        wardrobe = _neutralize_monochrome_hues(wardrobe)

    prompt = f'''Illustrate ONE single standalone comic illustration frame (full bleed, single image — NOT a multi-panel grid or split layout).
Shot framing: {shot}.
Art style: {style_desc}.{color_mode_line}{likeness_line}

Character identity locks in this frame:
{cast_section}

Scene direction: {scene}{spatial_block}

{wardrobe}

{verbatim_character_prompt(panel, req.characters)}

Strict rules:
- Illustrate ONLY this single scene as one unified artwork filling the entire canvas cleanly (NO comic borders, NO gutters, NO split panels).
- PURE ARTWORK ONLY: draw ZERO speech balloons, ZERO text boxes, ZERO subtitles, ZERO sound-effect lettering, ZERO panel numbers, and ZERO watermarks — dialogue and lettering will be typeset programmatically afterwards.{headroom_rule}{visible_cast_rule}'''.strip()
    return prompt, local_chars


def _demo_panel_preview(panel: PanelScript) -> str:
    """Offline clean single-panel preview PNG when no API key is configured."""
    width, height = 640, 480
    img = Image.new("RGB", (width, height), (248, 246, 240))
    draw = ImageDraw.Draw(img)
    font = _load_comic_font(20, bold=True)
    draw.rectangle((0, 0, width - 1, height - 1), outline=(17, 17, 17), width=4)
    draw.rectangle((0, 0, width, 44), fill=(28, 25, 23))
    draw.text((16, 11), f"PANEL {panel.panel_number} / OFFLINE PREVIEW (NO API KEY)", font=font, fill="white")
    draw.ellipse((260, 130, 380, 250), fill="white", outline=(40, 40, 40), width=3)
    draw.arc((210, 255, 430, 450), 180, 360, fill=(40, 40, 40), width=3)
    desc = (panel.scene_description or "")[:40]
    draw.text((24, 430), desc, font=_load_comic_font(16, bold=False), fill="#333333")
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode("utf-8")


async def generate_single_panel(req: PanelGenerateRequest) -> PanelGenerateResponse:
    """Generate one clean text-free comic panel artwork with panel-scoped reference locking."""
    if 'imagen' in (req.model or '').lower():
        raise ValueError('逐格精绘模式需要 Gemini 多模态图像模型（当前选择的 Imagen 不支持参考图输入）。')
    api_key = req.api_key or os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")
    prompt, _ = build_single_panel_prompt(req)
    if not api_key:
        return PanelGenerateResponse(
            status="demo_preview",
            panel_number=req.panel.panel_number,
            image_url=_demo_panel_preview(req.panel),
            revised_prompt=f"[Demo Single-Panel Mode]\n\n{prompt}",
            panel_meta=req.panel,
            reference_manifest=[],
        )

    prepared = req.model_copy(deep=True)
    to_translate: Dict[str, str] = {}
    for char in prepared.characters:
        if char.role_description.strip() and not char.role_description_en.strip() and _has_non_ascii(char.role_description):
            to_translate[f"char_{char.id}"] = char.role_description.strip()
    if prepared.panel.scene_description.strip() and not prepared.panel.scene_description_en.strip() and _has_non_ascii(prepared.panel.scene_description):
        to_translate["panel_scene"] = prepared.panel.scene_description.strip()
    if prepared.panel.shot_type.strip() and not prepared.panel.shot_type_en.strip() and _has_non_ascii(prepared.panel.shot_type):
        to_translate["panel_shot"] = prepared.panel.shot_type.strip()

    if to_translate:
        ref_hints = []
        ref_num = 0
        for char in prepared.characters:
            if char.image_base64:
                ref_num += 1
                ref_hints.append(f"{char.name} -> [Ref {ref_num}]")
        translated = await asyncio.to_thread(
            _translate_fields,
            to_translate,
            api_key,
            prepared.platform,
            prepared.project_id,
            prepared.location or "global",
            prepared.text_model,
            prepared.style,
            ref_hints,
        )
        for char in prepared.characters:
            val = translated.get(f"char_{char.id}")
            if isinstance(val, str) and val.strip():
                char.role_description_en = val.strip()
        if isinstance(translated.get("panel_scene"), str) and translated["panel_scene"].strip():
            prepared.panel.scene_description_en = translated["panel_scene"].strip()
        if isinstance(translated.get("panel_shot"), str) and translated["panel_shot"].strip():
            prepared.panel.shot_type_en = translated["panel_shot"].strip()

    prompt, local_chars = build_single_panel_prompt(prepared)
    from google.genai import types
    from .client_factory import create_genai_client

    client = None
    try:
        contents: List[Any] = [prompt]
        reference_manifest = _attach_character_refs(contents, local_chars, prepared.style, types)
        client, _ = create_genai_client(
            api_key=api_key,
            platform=prepared.platform,
            project=prepared.project_id,
            location=prepared.location or "global",
        )
        target_model = prepared.model or "gemini-2.5-flash-image"
        raw_bytes, _ = await _call_gemini_image(
            client,
            target_model,
            contents,
            prepared.aspect_ratio or "4:3",
            types,
            has_photos=bool(reference_manifest),
        )
        image_url = _normalize_jpeg_data_url(raw_bytes, quality=92)
        return PanelGenerateResponse(
            status="success",
            panel_number=prepared.panel.panel_number,
            image_url=image_url,
            revised_prompt=prompt,
            panel_meta=prepared.panel,
            reference_manifest=reference_manifest,
        )
    except Exception as e:
        raise RuntimeError(str(e).replace(api_key, "[REDACTED]")) from None
    finally:
        if client is not None:
            client.close()


def _load_comic_font(size: int, bold: bool = True) -> ImageFont.FreeTypeFont:
    candidates = (
        [
            ("/System/Library/Fonts/Hiragino Sans GB.ttc", 2),
            ("/System/Library/Fonts/STHeiti Medium.ttc", 1),
            ("/System/Library/Fonts/PingFang.ttc", 0),
            ("/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc", 0),
            ("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 0),
        ]
        if bold
        else [
            ("/System/Library/Fonts/Hiragino Sans GB.ttc", 0),
            ("/System/Library/Fonts/STHeiti Medium.ttc", 1),
            ("/System/Library/Fonts/PingFang.ttc", 0),
            ("/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc", 0),
            ("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 0),
        ]
    )
    for path_str, index in candidates:
        if Path(path_str).exists():
            try:
                return ImageFont.truetype(path_str, size, index=index)
            except OSError:
                continue
    return ImageFont.load_default(size=size)


def _wrap_bubble_lines(draw: ImageDraw.ImageDraw, text: str, font: ImageFont.ImageFont, max_width: int) -> List[str]:
    lines: List[str] = []
    for raw_para in (text or "").replace("\r", "").split("\n"):
        para = raw_para.strip()
        if not para:
            continue
        cur = ""
        for ch in para:
            candidate = cur + ch
            bbox = draw.textbbox((0, 0), candidate, font=font)
            if cur and (bbox[2] - bbox[0]) > max_width:
                lines.append(cur)
                cur = ch
            else:
                cur = candidate
        if cur:
            lines.append(cur)
    return lines or [""]


def _pick_quiet_corner(panel_img: Image.Image) -> str:
    """Return 'left' or 'right' depending on which upper corner has lower visual variance."""
    w, h = panel_img.size
    band_h = max(20, int(h * 0.28))
    left_crop = panel_img.crop((0, 0, w // 2, band_h)).convert("L")
    right_crop = panel_img.crop((w // 2, 0, w, band_h)).convert("L")
    left_var = ImageStat.Stat(left_crop).stddev[0]
    right_var = ImageStat.Stat(right_crop).stddev[0]
    return "left" if left_var <= right_var else "right"


def _draw_balloon_shape(
    draw: ImageDraw.ImageDraw,
    box: Tuple[int, int, int, int],
    tail_tip: Tuple[int, int],
    kind: str,
    scale: int = 2,
) -> None:
    x1, y1, x2, y2 = box
    cx, cy = (x1 + x2) // 2, (y1 + y2) // 2
    stroke = 5 if scale >= 2 else 3
    fill = (255, 255, 255, 248)
    ink = (17, 17, 17, 255)

    if kind == "thought":
        w, h = x2 - x1, y2 - y1
        r = max(24 * scale, min(w, h) // 4)
        points = []
        steps = 16
        for i in range(steps):
            ang = 2 * math.pi * i / steps
            px = int(cx + (w * 0.44) * math.cos(ang))
            py = int(cy + (h * 0.42) * math.sin(ang))
            points.append((px, py))
        for px, py in points:
            draw.ellipse((px - r, py - r, px + r, py + r), fill=ink, outline=ink, width=stroke)
        for px, py in points:
            ir = r - stroke
            draw.ellipse((px - ir, py - ir, px + ir, py + ir), fill=fill)
        draw.ellipse((x1 + stroke, y1 + stroke, x2 - stroke, y2 - stroke), fill=fill)
        for frac, rad in ((0.28, 12 * scale), (0.56, 8 * scale), (0.82, 5 * scale)):
            dx = int(cx + (tail_tip[0] - cx) * frac)
            dy = int(y2 + (tail_tip[1] - y2) * frac)
            draw.ellipse((dx - rad, dy - rad, dx + rad, dy + rad), fill=fill, outline=ink, width=max(3, stroke - 1))
        return

    if kind == "shout":
        w, h = x2 - x1, y2 - y1
        spikes = 18
        pts = []
        for i in range(spikes * 2):
            ang = 2 * math.pi * i / (spikes * 2)
            mul = 1.14 if i % 2 == 0 else 0.90
            px = int(cx + (w * 0.52 * mul) * math.cos(ang))
            py = int(cy + (h * 0.52 * mul) * math.sin(ang))
            pts.append((px, py))
        draw.polygon(pts, fill=fill, outline=ink, width=stroke + 1)
        return

    if kind == "whisper":
        radius = min(36 * scale, (y2 - y1) // 2)
        draw.rounded_rectangle(box, radius=radius, fill=fill, outline=ink, width=max(3, stroke - 2))
        for frac, rad in ((0.30, 6 * scale), (0.60, 5 * scale), (0.85, 4 * scale)):
            dx = int(cx + (tail_tip[0] - cx) * frac)
            dy = int(y2 + (tail_tip[1] - y2) * frac)
            draw.ellipse((dx - rad, dy - rad, dx + rad, dy + rad), fill=fill, outline=ink, width=3)
        return

    base_x = max(x1 + 36 * scale, min(x2 - 36 * scale, cx + (16 * scale if tail_tip[0] > cx else -16 * scale)))
    tail_half = 14 * scale
    tail_poly = ((base_x - tail_half, y2 - 14 * scale), (base_x + tail_half, y2 - 14 * scale), tail_tip)
    draw.polygon(tail_poly, fill=ink, outline=ink, width=stroke)
    radius = min(44 * scale, (y2 - y1) // 2)
    draw.rounded_rectangle(box, radius=radius, fill=fill, outline=ink, width=stroke)
    inner_poly = ((base_x - tail_half + stroke, y2 - 18 * scale), (base_x + tail_half - stroke, y2 - 18 * scale), (tail_tip[0], tail_tip[1] - stroke * 2))
    draw.polygon(inner_poly, fill=fill)


def _render_panel_with_lettering(panel_img: Image.Image, panel: PanelScript, sound_effect_mode: str, cell_w: int, cell_h: int) -> Image.Image:
    base = ImageOps.fit(panel_img.convert("RGB"), (cell_w, cell_h), method=Image.LANCZOS)
    visible_bubbles = [b for b in panel.bubbles if (b.text or "").strip()]
    effect = ""
    if sound_effect_mode == "auto":
        cleaned = re.sub(r'^\s*(?:拟声词|音效|SFX|sound effect)\s*[：:]\s*', '', panel.sound_effect or '', flags=re.I).strip()
        if cleaned and cleaned.lower() not in ("none", "null", "无"):
            effect = cleaned

    if not visible_bubbles and not effect:
        return base

    scale = 2
    sw, sh = cell_w * scale, cell_h * scale
    overlay = Image.new("RGBA", (sw, sh), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)

    first_side = _pick_quiet_corner(base)
    margin = 18 * scale
    max_bw = int(sw * 0.44)
    occupied: List[Tuple[int, int, int, int]] = []
    col_y = {"left": margin, "right": margin}

    for i, bubble in enumerate(visible_bubbles[:4]):
        side = first_side if i == 0 else ("right" if i % 2 == 1 and first_side == "left" else "left" if i % 2 == 1 else first_side)
        max_bw_cur = int(sw * 0.56) if (len(visible_bubbles) == 1 and len(bubble.text.strip()) > 26) else max_bw

        font_size = 27 * scale
        lines: List[str] = []
        while font_size >= 19 * scale:
            font = _load_comic_font(font_size, bold=True)
            lines = _wrap_bubble_lines(draw, bubble.text.strip(), font, max_bw_cur - 44 * scale)
            if len(lines) <= 6:
                break
            font_size -= 2 * scale
        font = _load_comic_font(font_size, bold=True)

        line_heights = [draw.textbbox((0, 0), ln, font=font)[3] - draw.textbbox((0, 0), ln, font=font)[1] for ln in lines]
        line_widths = [draw.textbbox((0, 0), ln, font=font)[2] - draw.textbbox((0, 0), ln, font=font)[0] for ln in lines]
        line_gap = 7 * scale
        pad_x, pad_y = 24 * scale, 18 * scale
        text_w = max(line_widths, default=80 * scale)
        text_h = sum(line_heights) + line_gap * max(0, len(lines) - 1)
        bw = min(max_bw_cur, text_w + pad_x * 2)
        bh = text_h + pad_y * 2

        top = col_y[side]
        if top + bh + margin > int(sh * 0.68):
            other = "right" if side == "left" else "left"
            if col_y[other] + bh + margin < int(sh * 0.68):
                side = other
                top = col_y[side]

        x1 = margin if side == "left" else sw - margin - bw
        x2 = x1 + bw
        y1 = top
        y2 = min(sh - margin, y1 + bh)
        col_y[side] = y2 + 16 * scale

        tail_x = int(x1 + bw * (0.62 if side == "left" else 0.38))
        tail_y = min(sh - margin, y2 + 34 * scale)
        box = (x1, y1, x2, y2)
        occupied.append(box)
        _draw_balloon_shape(draw, box, (tail_x, tail_y), bubble.kind, scale=scale)

        ty = y1 + ((y2 - y1) - text_h) // 2
        for idx, ln in enumerate(lines):
            lw = line_widths[idx]
            tx = x1 + (bw - lw) // 2
            draw.text((tx, ty), ln, font=font, fill=(17, 17, 17, 255))
            ty += line_heights[idx] + line_gap

    if effect:
        sfx_size = 44 * scale if len(effect) <= 4 else 34 * scale
        sfx_font = _load_comic_font(sfx_size, bold=True)
        bbox = draw.textbbox((0, 0), effect, font=sfx_font)
        ew, eh = bbox[2] - bbox[0], bbox[3] - bbox[1]
        ex = sw - margin - ew - 10 * scale if col_y["right"] <= col_y["left"] else margin + 10 * scale
        ey = sh - margin - eh - 12 * scale
        if any(not (ex + ew < bx1 or ex > bx2 or ey + eh < by1 or ey > by2) for (bx1, by1, bx2, by2) in occupied):
            ex = margin + 10 * scale if ex > sw // 2 else sw - margin - ew - 10 * scale
        draw.text((ex, ey), effect, font=sfx_font, fill=(17, 17, 17, 255), stroke_width=8 * scale, stroke_fill=(255, 255, 255, 255))

    downsampled = overlay.resize((cell_w, cell_h), resample=Image.LANCZOS)
    return Image.alpha_composite(base.convert("RGBA"), downsampled).convert("RGB")


def compose_comic_page(req: ComicComposeRequest) -> ComicGenerateResponse:
    """Assemble text-free panel artworks into a unified comic page with crisp programmatic balloons."""
    count = len(req.panels)
    columns, rows = (1, count) if req.layout == "vertical" else {4: (2, 2), 6: (2, 3), 8: (2, 4), 12: (3, 4)}[count]
    cell_w, cell_h = (960, 720)
    margin, gutter = 32, 22
    total_w = margin * 2 + columns * cell_w + (columns - 1) * gutter
    total_h = margin * 2 + rows * cell_h + (rows - 1) * gutter
    bg_color = (255, 255, 255) if req.style in MONOCHROME_STYLES else (255, 253, 248)
    canvas = Image.new("RGB", (total_w, total_h), bg_color)
    canvas_draw = ImageDraw.Draw(canvas)

    normalized_artworks: List[str] = []
    for idx, (panel, art_url) in enumerate(zip(req.panels, req.panel_artworks)):
        raw_bytes, _ = _decode_reference_image(art_url, f"第 {panel.panel_number} 格")
        normalized_artworks.append(_normalize_jpeg_data_url(raw_bytes, quality=86))
        with Image.open(io.BytesIO(raw_bytes)) as panel_im:
            rendered = _render_panel_with_lettering(panel_im, panel, req.sound_effect_mode, cell_w, cell_h)
        col = idx % columns
        row = idx // columns
        x = margin + col * (cell_w + gutter)
        y = margin + row * (cell_h + gutter)
        canvas.paste(rendered, (x, y))
        canvas_draw.rectangle((x - 2, y - 2, x + cell_w + 1, y + cell_h + 1), outline=(17, 17, 17), width=4)

    out = io.BytesIO()
    canvas.save(out, format="JPEG", quality=86, optimize=True)
    composed_url = "data:image/jpeg;base64," + base64.b64encode(out.getvalue()).decode("utf-8")

    summary_lines = [f"[Panel-by-Panel Mode · {count} panels · {req.layout}]"]
    for panel in req.panels:
        summary_lines.append(f"Panel {panel.panel_number} ({panel.shot_type_en or panel.shot_type}): {panel.scene_description_en or panel.scene_description}")

    return ComicGenerateResponse(
        status=req.status,
        image_url=composed_url,
        revised_prompt="\n".join(summary_lines),
        panels_meta=[p.model_dump() for p in req.panels],
        panel_artworks=normalized_artworks,
        reference_manifest=req.reference_manifest,
    )
