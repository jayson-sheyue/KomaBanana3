"""Titled covers and self-contained collected editions."""
import asyncio
import base64
import html
import io
import json
import os
from pathlib import Path
from typing import Literal, Optional

from PIL import Image, ImageDraw, ImageFont, ImageOps, ImageStat
from pydantic import BaseModel, Field, model_validator
from .models import CharacterRef, ComicGenerateResponse
from .series_store import SeriesProject, validate_image
from .script_engine import STYLE_DESCRIPTIONS, MONOCHROME_STYLES
from .comic_engine import (
    _attach_character_refs,
    _color_mode_prompt,
    _has_non_ascii,
    _likeness_prompt,
    _neutralize_monochrome_hues,
    _sanitize_photo_anchored_scene,
    _translate_fields,
)


class VisualRequest(BaseModel):
    api_key: Optional[str] = None
    platform: str = 'gemini_api'
    project_id: Optional[str] = None
    location: str = 'global'
    model: str = 'gemini-2.5-flash-image'
    text_model: Optional[str] = None
    characters: list[CharacterRef] = Field(default_factory=list, max_length=12)
    style: str = 'manga_bw'


class CoverRequest(VisualRequest):
    title: str = Field(default='', max_length=200)
    subtitle: str = Field(default='', max_length=300)
    prompt: str = Field(min_length=1, max_length=10000)
    title_placement: Literal['overlay_top', 'overlay_bottom', 'none'] = 'overlay_top'

    @model_validator(mode='after')
    def require_title_when_visible(self):
        if self.title_placement != 'none' and not self.title.strip():
            raise ValueError('Enter a cover title or choose no-text placement.')
        return self


class CoverComposeRequest(BaseModel):
    raw_image: str = Field(min_length=1)
    title: str = Field(default='', max_length=200)
    subtitle: str = Field(default='', max_length=300)
    title_placement: Literal['overlay_top', 'overlay_bottom', 'none'] = 'overlay_top'
    style: str = 'manga_bw'

    @model_validator(mode='after')
    def require_title_when_visible(self):
        if self.title_placement != 'none' and not self.title.strip():
            raise ValueError('Enter a cover title or choose no-text placement.')
        return self


class BookRequest(BaseModel):
    chapter_ids: list[str] = Field(min_length=1, max_length=100)
    mode: Literal['paged', 'scroll'] = 'paged'
    include_covers: bool = True
    skip_unrendered: bool = False


def decode_image(value):
    validate_image(value)
    with Image.open(io.BytesIO(base64.b64decode(value.split(',', 1)[1], validate=True))) as image:
        if getattr(image, 'n_frames', 1) > 1:
            raise ValueError('Animated images are not supported for this operation; use a static image.')
        if image.width * image.height > 25_000_000:
            raise ValueError('Image exceeds 25 megapixels; resize before editing.')
        return ImageOps.exif_transpose(image).convert('RGBA')


def png_url(image):
    output = io.BytesIO()
    image.save(output, format='PNG')
    return validate_image('data:image/png;base64,' + base64.b64encode(output.getvalue()).decode())


def jpeg_url(image, quality=92):
    output = io.BytesIO()
    image.convert('RGB').save(output, format='JPEG', quality=quality, optimize=True)
    return validate_image('data:image/jpeg;base64,' + base64.b64encode(output.getvalue()).decode())


def image_part(value):
    from google.genai import types
    validate_image(value)
    prefix, payload = value.split(',', 1)
    return types.Part.from_bytes(data=base64.b64decode(payload), mime_type=prefix[5:].split(';')[0])


async def visual_call(req, prompt, initial_images=(), aspect_ratio=None, manifest_out=None):
    """Generate cover artwork using only the selected characters' reference photos with strict [Ref N] binding."""
    from google.genai import types
    from .client_factory import create_genai_client
    key = req.api_key or os.getenv('GEMINI_API_KEY') or os.getenv('GOOGLE_API_KEY')
    if not key:
        raise ValueError('Configure an API key before generating covers.')
    if 'imagen' in req.model.lower():
        raise ValueError('Choose a Gemini image model for cover generation.')
    contents = [prompt]
    for label, value in initial_images:
        contents.extend([label, image_part(value)])
    attached = _attach_character_refs(contents, req.characters, req.style, types)
    if manifest_out is not None:
        manifest_out.extend(attached)
    client = None
    try:
        client, _ = create_genai_client(api_key=key, platform=req.platform, project=req.project_id, location=req.location)
        config = types.GenerateContentConfig(response_modalities=['IMAGE', 'TEXT'], **({'image_config': types.ImageConfig(aspect_ratio=aspect_ratio)} if aspect_ratio else {}))
        response = await asyncio.to_thread(client.models.generate_content, model=req.model, contents=contents, config=config)
        for candidate in getattr(response, 'candidates', []) or []:
            for part in getattr(getattr(candidate, 'content', None), 'parts', []) or []:
                inline = getattr(part, 'inline_data', None)
                if inline and getattr(inline, 'data', None):
                    mime = inline.mime_type or 'image/png'
                    return decode_image('data:' + mime + ';base64,' + base64.b64encode(inline.data).decode())
        raise RuntimeError('The selected model returned no image. Existing artwork was retained.')
    except Exception as error:
        raise RuntimeError(str(error).replace(key, '[REDACTED]')) from None
    finally:
        if client is not None:
            client.close()


def title_font(size, text):
    candidates = [
        ('/System/Library/Fonts/Hiragino Sans GB.ttc', 2),
        ('/System/Library/Fonts/PingFang.ttc', 0),
        ('/System/Library/Fonts/STHeiti Medium.ttc', 0),
        ('/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc', 0),
        ('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc', 0),
        ('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 0),
        ('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 0),
    ]
    for path, index in candidates:
        if Path(path).exists():
            if any(ord(c) > 0x2fff for c in text) and 'DejaVu' in path:
                continue
            return ImageFont.truetype(path, size, index=index)
    if any(ord(c) > 0x2fff for c in text):
        raise ValueError('A CJK font is required for this cover title (Hiragino, PingFang or Noto Sans CJK).')
    return ImageFont.load_default(size=size)


def wrap_title(draw, text, font, width):
    lines, line = [], ''
    for char in text:
        if char == '\n' or (line and draw.textlength(line + char, font=font) > width):
            lines.append(line); line = ''
        if char != '\n':
            line += char
    if line:
        lines.append(line)
    return lines


def _gradient_scrim(width, height, grad_height, edge_rgb, max_alpha, at_bottom=False):
    ramp = Image.new('L', (1, grad_height))
    values = []
    for y in range(grad_height):
        t = (y / max(1, grad_height - 1)) if at_bottom else (1.0 - y / max(1, grad_height - 1))
        values.append(int(round((t ** 1.55) * max_alpha)))
    ramp.putdata(values)
    alpha_band = ramp.resize((width, grad_height))
    overlay = Image.new('RGBA', (width, height), (0, 0, 0, 0))
    fill = Image.new('RGBA', (width, grad_height), (*edge_rgb, 255))
    fill.putalpha(alpha_band)
    overlay.paste(fill, (0, height - grad_height if at_bottom else 0))
    return overlay


def letter_cover(artwork, title, subtitle='', placement='overlay_top', style='manga_bw'):
    w, h = 1024, 1365
    canvas = ImageOps.fit(artwork.convert('RGBA'), (w, h), method=Image.Resampling.LANCZOS)
    clean_title = (title or '').strip()
    clean_sub = (subtitle or '').strip()
    if placement == 'none' or (not clean_title and not clean_sub):
        return canvas.convert('RGB')

    probe = ImageDraw.Draw(canvas)
    size = 76
    while True:
        font = title_font(size, clean_title or clean_sub)
        lines = wrap_title(probe, clean_title, font, 880) if clean_title else []
        if len(lines) <= 3 or size <= 28:
            break
        size -= 2
    subsize = 28
    subfont = title_font(subsize, clean_sub or clean_title)
    sublines = wrap_title(probe, clean_sub, subfont, 860)[:2] if clean_sub else []

    line_step = int(size * 1.24)
    title_h = len(lines) * line_step
    sub_h = (len(sublines) * 38 + 14) if sublines else 0
    block_h = title_h + sub_h
    at_bottom = placement == 'overlay_bottom'
    start_y = max(48, h - 58 - block_h) if at_bottom else 48
    band_top = max(0, start_y - 30) if at_bottom else 0
    band_bot = h if at_bottom else min(h, start_y + block_h + 44)
    luma_crop = canvas.crop((48, band_top, w - 48, max(band_top + 1, band_bot))).convert('L')
    mean_luma = ImageStat.Stat(luma_crop).mean[0]
    is_dark = mean_luma < 145
    grad_h = min(460, block_h + 210)
    scrim = _gradient_scrim(
        w, h, grad_h,
        edge_rgb=(12, 12, 16) if is_dark else (252, 250, 242),
        max_alpha=155 if is_dark else 135,
        at_bottom=at_bottom,
    )
    canvas = Image.alpha_composite(canvas, scrim)
    draw = ImageDraw.Draw(canvas)

    if is_dark:
        title_fill, title_stroke = '#fffef6', '#111111'
        sub_fill = '#e9e4d4' if style in MONOCHROME_STYLES else '#fff0a8'
        sub_stroke, shadow_fill = '#111111', (0, 0, 0, 120)
    else:
        title_fill, title_stroke = '#121212', '#fffef8'
        sub_fill, sub_stroke, shadow_fill = '#262626', '#fffef8', (255, 255, 255, 110)

    y = start_y
    for line in lines:
        draw.text((w // 2 + 3, y + 4), line, font=font, fill=shadow_fill, stroke_width=8, stroke_fill=shadow_fill, anchor='ma')
        draw.text((w // 2, y), line, font=font, fill=title_fill, stroke_width=8, stroke_fill=title_stroke, anchor='ma')
        y += line_step
    if sublines:
        y += 14
        for line in sublines:
            draw.text((w // 2, y), line, font=subfont, fill=sub_fill, stroke_width=5, stroke_fill=sub_stroke, anchor='ma')
            y += 38
    return canvas.convert('RGB')


async def generate_cover(req: CoverRequest):
    # Validate font availability before making a paid request.
    title_font(32, (req.title or '') + (req.subtitle or '') or 'A')
    prepared = req.model_copy(deep=True)
    key = prepared.api_key or os.getenv('GEMINI_API_KEY') or os.getenv('GOOGLE_API_KEY')
    photo_chars = [c for c in prepared.characters if c.image_base64]

    translated_scene = ''
    if key:
        to_translate = {}
        for c in prepared.characters:
            if c.role_description.strip() and not c.role_description_en.strip() and _has_non_ascii(c.role_description):
                to_translate[f'char_{c.id}'] = c.role_description.strip()
        if prepared.prompt.strip() and _has_non_ascii(prepared.prompt):
            to_translate['panel_cover_scene'] = prepared.prompt.strip()
        if to_translate:
            ref_hints = [f'{c.name} -> [Ref {idx}]' for idx, c in enumerate(photo_chars, 1)]
            translated = await asyncio.to_thread(
                _translate_fields,
                to_translate,
                key,
                prepared.platform,
                prepared.project_id,
                prepared.location or 'global',
                prepared.text_model,
                prepared.style,
                ref_hints,
            )
            for c in prepared.characters:
                val = translated.get(f'char_{c.id}')
                if isinstance(val, str) and val.strip():
                    c.role_description_en = val.strip()
            scene_val = translated.get('panel_cover_scene')
            if isinstance(scene_val, str) and scene_val.strip():
                translated_scene = scene_val.strip()

    monochrome = prepared.style in MONOCHROME_STYLES
    char_lines = []
    ref_num = 0
    for c in prepared.characters:
        desc = (c.role_description_en or c.role_description).strip()
        desc_part = f': {desc}' if desc else ''
        if c.image_base64:
            ref_num += 1
            char_lines.append(
                f"- [Ref {ref_num}] {c.name}{desc_part}. Reference Image {ref_num} ([Ref {ref_num}]) is {c.name}'s exact face — copy their skull proportions, hairline, eyebrows, eye size, nose, and jawline faithfully."
            )
        else:
            char_lines.append(f'- {c.name}{desc_part}.')

    scene_text = (translated_scene or prepared.prompt).strip()
    if photo_chars:
        scene_text = _sanitize_photo_anchored_scene(scene_text)
    if monochrome:
        scene_text = _neutralize_monochrome_hues(scene_text)

    cast_section = '\n'.join(char_lines) if char_lines else '- Compose the cover scene without reusing recurring cast photos.'
    likeness_line = _likeness_prompt(multi_panel=False) if photo_chars else ''
    color_rule = _color_mode_prompt(monochrome)
    portrait_framing = (
        '\nSubject framing & likeness visibility: Frame each [Ref N] character in clear medium/medium-full portrait scale so facial proportions match Reference Image [Ref N] accurately; avoid tiny distant faces.'
        if photo_chars
        else ''
    )
    space_rule = {
        'overlay_top': 'Composition rule: Leave open, uncluttered negative space (such as open sky, light mist, or clean architectural ceiling/wall) across the upper 24% of the frame so a magazine title can blend naturally over it.',
        'overlay_bottom': 'Composition rule: Leave uncluttered negative space across the bottom 20% of the frame so a title can blend naturally over the foreground.',
        'none': 'Full-bleed cinematic cover composition.',
    }[prepared.title_placement]
    prompt = f'''STRICT TEXT-FREE FULL-BLEED COMIC COVER ARTWORK: No lettering, no title calligraphy, no logos, no speech balloons, no watermarks, signatures, or gibberish text anywhere inside this artwork.
Create a single full-bleed comic cover illustration, not a comic page or panel grid.
Art style: {STYLE_DESCRIPTIONS.get(prepared.style, prepared.style)}.{color_rule}{likeness_line}{portrait_framing}

Character identity locks on this cover:
{cast_section}

{space_rule}
Scene and characters: {scene_text}
Remember: zero embedded text anywhere — the exact title will be typeset directly over the full-bleed illustration by the application.'''
    manifest = []
    artwork = await visual_call(prepared, prompt, aspect_ratio='3:4', manifest_out=manifest)
    raw_url = jpeg_url(artwork, quality=92)
    composed = letter_cover(artwork, prepared.title, prepared.subtitle, placement=prepared.title_placement, style=prepared.style)
    return ComicGenerateResponse(
        image_url=jpeg_url(composed, quality=93),
        revised_prompt=prompt + f'\nPlacement: {prepared.title_placement}\nTypeset title: {prepared.title}\nTypeset subtitle: {prepared.subtitle}',
        panels_meta=[],
        panel_artworks=[raw_url],
        reference_manifest=manifest,
    )


def compose_cover(req: CoverComposeRequest):
    title_font(32, (req.title or '') + (req.subtitle or '') or 'A')
    artwork = decode_image(req.raw_image)
    raw_url = jpeg_url(artwork, quality=92)
    composed = letter_cover(artwork, req.title, req.subtitle, placement=req.title_placement, style=req.style)
    return ComicGenerateResponse(
        status='success',
        image_url=jpeg_url(composed, quality=93),
        revised_prompt=f'Re-typeset cover ({req.title_placement}): {req.title}',
        panels_meta=[],
        panel_artworks=[raw_url],
    )


def selected_image(asset):
    return next((v.result.image_url for v in asset.renders if v.id == asset.selected_render_id and v.result.status in ('success', 'imported')), None)


def book_pages(project: SeriesProject, req: BookRequest):
    wanted = set(req.chapter_ids)
    if len(wanted) != len(req.chapter_ids) or not wanted.issubset({c.id for c in project.chapters}):
        raise ValueError('Select valid chapters once each.')
    pages, missing = [], []
    if req.include_covers and (image := selected_image(project.cover)):
        pages.append({'chapter':project.name,'title':project.cover.title or project.name,'image':image})
    content_count = 0
    for chapter in project.chapters:
        if chapter.id not in wanted:
            continue
        if req.include_covers and (image := selected_image(chapter.cover)):
            pages.append({'chapter':chapter.title,'title':chapter.cover.title or chapter.title,'image':image})
        for episode in project.episodes:
            if episode.chapter_id != chapter.id:
                continue
            if image := selected_image(episode):
                content_count += 1
                pages.append({'chapter':chapter.title,'title':episode.title,'image':image})
            else:
                missing.append(episode.title)
    if missing and not req.skip_unrendered:
        raise ValueError(f'{len(missing)} pages have no selected final artwork. Generate them or explicitly enable skipping unrendered pages.')
    if not content_count:
        raise ValueError('The selected chapters contain no final comic pages to export.')
    return pages, missing


def export_book(project: SeriesProject, req: BookRequest):
    pages, missing = book_pages(project, req)
    # Only artwork and display titles; never scripts, model prompts, credentials or photos.
    payload = json.dumps(pages, ensure_ascii=False).replace('<', '\\u003c').replace('&','\\u0026')
    title = html.escape(project.name)
    return f'''<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{title}</title><style>
*{{box-sizing:border-box}}body{{margin:0;background:#181818;color:#f8f5ec;font:15px system-ui,sans-serif}}header{{position:sticky;top:0;background:#111;z-index:2;padding:10px 16px;display:flex;gap:10px;align-items:center;flex-wrap:wrap}}h1{{font-size:16px;margin:0 auto 0 0;overflow-wrap:anywhere}}button,select{{font:inherit;padding:8px;border:1px solid #aaa;background:#fffdf5;color:#111;border-radius:3px;max-width:100%}}button:disabled{{opacity:.5}}#counter{{font-variant-numeric:tabular-nums}}main{{margin:auto;max-width:1100px;padding:12px}}figure{{margin:0 auto 18px;text-align:center;scroll-margin-top:100px}}img{{max-width:100%;height:auto;display:block;margin:auto}}figcaption{{padding:10px;color:#ddd;font-size:12px}}body.paged img{{max-height:calc(100dvh - 150px);width:auto;object-fit:contain}}.notice{{padding:8px 16px;margin:0;font-size:12px;color:#ded2b2}}[hidden]{{display:none!important}}
</style><header><h1>{title}</h1><label>阅读模式 <select id="mode"><option value="paged">翻页</option><option value="scroll">下拉</option></select></label><label>章节 <select id="chapters"></select></label><button id="prev">上一页</button><span id="counter"></span><button id="next">下一页</button></header>
<p class="notice">共 {len(pages)} 张图片；已跳过 {len(missing)} 页未出成稿内容。离线合订本 · 键盘 ← → 翻页</p><main id="pages"></main>
<script type="application/json" id="bookData">{payload}</script><script>
const pages=JSON.parse(document.getElementById('bookData').textContent),root=document.getElementById('pages'),mode=document.getElementById('mode'),chapters=document.getElementById('chapters');let current=0;
const figures=pages.map((page,index)=>{{const f=document.createElement('figure'),img=document.createElement('img'),cap=document.createElement('figcaption');img.src=page.image;img.alt=page.title;img.loading=index?'lazy':'eager';cap.textContent=(index+1)+' / '+pages.length+' · '+page.chapter+' · '+page.title;f.append(img,cap);root.append(f);if(!pages.slice(0,index).some(p=>p.chapter===page.chapter))chapters.add(new Option(page.chapter,String(index)));return f;}});
function render(){{document.body.className=mode.value;figures.forEach((f,i)=>f.hidden=mode.value==='paged'&&i!==current);document.getElementById('counter').textContent=(current+1)+' / '+pages.length;document.getElementById('prev').disabled=current===0;document.getElementById('next').disabled=current===pages.length-1;let entry=[...chapters.options].filter(o=>Number(o.value)<=current).pop();if(entry)chapters.value=entry.value;}}
function go(index){{current=Math.max(0,Math.min(pages.length-1,index));render();if(mode.value==='scroll')figures[current].scrollIntoView({{block:'start'}});else window.scrollTo(0,0);}}
document.getElementById('prev').onclick=()=>go(current-1);document.getElementById('next').onclick=()=>go(current+1);chapters.onchange=()=>go(Number(chapters.value));mode.onchange=()=>{{render();if(mode.value==='scroll')figures[current].scrollIntoView({{block:'start'}});}};
document.addEventListener('keydown',e=>{{if(['INPUT','SELECT','TEXTAREA','BUTTON'].includes(document.activeElement.tagName))return;if(e.key==='ArrowRight'){{e.preventDefault();go(current+1);}}if(e.key==='ArrowLeft'){{e.preventDefault();go(current-1);}}}});
const observer=new IntersectionObserver(entries=>{{if(mode.value!=='scroll')return;const first=entries.filter(e=>e.isIntersecting).sort((a,b)=>a.boundingClientRect.top-b.boundingClientRect.top)[0];if(first){{current=figures.indexOf(first.target);render();}}}},{{rootMargin:'-80px 0px -40% 0px'}});figures.forEach(f=>observer.observe(f));mode.value={json.dumps(req.mode)};render();
</script></html>'''
