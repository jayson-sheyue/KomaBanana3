import os
import json
import logging
from typing import Optional, List
from .models import ScriptRequest, ScriptResponse, PanelScript
from .character_labels import (
    source_character_labels, apply_character_labels,
    source_character_appearance_quotes, apply_character_appearance_quotes,
    recover_character_appearance_quotes,
)

logger = logging.getLogger(__name__)

STYLE_DESCRIPTIONS = {
    "realistic_bw": "High-contrast pure black-and-white monochrome graphic novel ink illustration, bold solid pitch-black ink fills (beta black) and crisp black linework with subtle halftone shadow dots on pure white paper ONLY, zero color, zero skin tones, natural human facial proportions",
    "realistic_color": "Semi-realistic full-color graphic novel illustration, clean ink outlines, natural lighting and skin tones, natural human proportions",
    "manga_bw": "High-contrast pure black-and-white monochrome manga ink linework, bold solid black ink fills, crisp screentone shadows on pure white paper ONLY, dynamic panel composition, zero color",
    "colorful_webtoon": "Modern full-color digital comic illustration, clean ink outlines, bright balanced lighting, vibrant palette",
    "vintage_comic": "Classic vintage comic print aesthetic, bold black ink contours, subtle halftone print dots, warm nostalgic color palette",
    "anime_cinematic": "Cinematic cel-shaded comic illustration, dramatic atmospheric lighting, richly painted backgrounds",
    "chibi_cute": "Playful soft pastel cartoon comic aesthetic, clean rounded ink outlines, warm lighthearted shading",
}

MONOCHROME_STYLES = frozenset({"realistic_bw", "manga_bw"})

FALLBACK_TEMPLATES = {
    "zh": [
        {
            "title": "打工人的暴雨奇遇",
            "synopsis": "精心打扮准备出门，结果遭遇水坑飞车，最终悲催迟到但收获奇妙幽默感。",
            "panels": [
                {
                    "panel_number": 1,
                    "phase": "起 (Setup)",
                    "shot_type": "中远景 (Medium-Wide Shot)",
                    "scene_description": "角色撑着伞站在街边，发型整洁，自信满满地准备迈步走向地铁站，周围细雨绵绵。",
                    "speech_bubble": "今天又是充满干劲的一天！",
                    "sound_effect": "淅淅沥沥..."
                },
                {
                    "panel_number": 2,
                    "phase": "承 (Build-up)",
                    "shot_type": "中景侧视 (Profile Medium Shot)",
                    "scene_description": "一辆黄色出租车飞驰入画，轮胎猛烈压过街边积水深坑，水花高高激起，角色错愕转头。",
                    "speech_bubble": "等等，那个水坑……！",
                    "sound_effect": "轰隆——呼呼！"
                },
                {
                    "panel_number": 3,
                    "phase": "转 (Twist)",
                    "shot_type": "大特写 (Extreme Close-Up)",
                    "scene_description": "泥水如瀑布般迎面扑来，角色的眼镜被泥水糊满，头发湿漉漉塌下，嘴巴变成波浪形的震惊呆滞状态。",
                    "speech_bubble": "（大脑一片空白）",
                    "sound_effect": "啪叽！！哗啦——"
                },
                {
                    "panel_number": 4,
                    "phase": "合 (Punchline)",
                    "shot_type": "全景搞笑定格 (Wide Comedic Shot)",
                    "scene_description": "角色浑身泥泞地站在公司打卡机前，打卡机赫然显示「已迟到 09:01」，角色灵魂从嘴里飘出一半，手里还捏着滴水泥的雨伞。",
                    "speech_bubble": "老板早，今天我是泥水怪兽...",
                    "sound_effect": "滴！迟到！"
                }
            ]
        }
    ],
    "en": [
        {
            "title": "A Rainy Day Surprise",
            "synopsis": "Dressed up for an important day, only to be splashed by a passing cab and arrive as a mud monster.",
            "panels": [
                {
                    "panel_number": 1,
                    "phase": "Setup",
                    "shot_type": "Medium-Wide Shot",
                    "scene_description": "Character holding an umbrella by the sidewalk, perfectly dressed and ready to conquer the morning commute.",
                    "speech_bubble": "Today is going to be my lucky day!",
                    "sound_effect": "pitter-patter..."
                },
                {
                    "panel_number": 2,
                    "phase": "Build-up",
                    "shot_type": "Profile Action Shot",
                    "scene_description": "A speeding yellow taxi hits a giant puddle right by the curb, launching a tidal wave of muddy water.",
                    "speech_bubble": "Wait, not the puddle...!",
                    "sound_effect": "VROOOOM!"
                },
                {
                    "panel_number": 3,
                    "phase": "Twist",
                    "shot_type": "Extreme Close-Up",
                    "scene_description": "Slow-motion freeze frame as the mud hits. Glasses covered in muck, hair completely soaked, blank shock on character's face.",
                    "speech_bubble": "(Absolute soul-draining silence)",
                    "sound_effect": "SPLAAAASH!"
                },
                {
                    "panel_number": 4,
                    "phase": "Punchline",
                    "shot_type": "Wide Comedic Freeze",
                    "scene_description": "Dripping wet character standing in front of the office clock which shows 09:01 AM (LATE), spirit leaving the body.",
                    "speech_bubble": "Good morning team, I am now a swamp creature.",
                    "sound_effect": "BEEP! LATE!"
                }
            ]
        }
    ]
}

def generate_script_llm(req: ScriptRequest) -> ScriptResponse:
    """Generate a single-page storyboard directly from the user's prompt and page cast."""
    api_key = req.api_key or os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")

    char_context = ""
    if req.characters:
        char_context = "Characters in this episode:\n"
        ref_idx = 0
        for idx, char in enumerate(req.characters, 1):
            if char.image_base64:
                ref_idx += 1
                ref_tag = f" [Ref {ref_idx}]"
            else:
                ref_tag = ""
            char_context += f"- Character {idx} (id={char.id}, name={char.name}){ref_tag}: {char.role_description}\n"

    lang_name = "Simplified Chinese" if req.language == "zh" else "English"
    monochrome_rule = (
        "\n- Monochrome palette rule: Because the target style is strictly black-and-white ink, do NOT use color adjectives (such as navy, blue, red, brown, yellow, green, or golden) in `scene_description_en`; describe dark/light contrast, fabrics, and ink/tonal shading instead."
        if req.style in MONOCHROME_STYLES
        else ""
    )
    source_labels = source_character_labels(req.prompt, req.characters, {})
    source_quotes = source_character_appearance_quotes(req.prompt, req.characters, {})

    system_prompt = f"""You are a comic storyboard writer and visual director.
Adapt the user's prompt faithfully into a single {req.panel_count}-panel comic page.
- Fill every panel directly from the user's prompt, characters, and tone without inventing unrelated subplots or forced gags.
- Keep character names and stated appearance traits (face, hair, glasses, outfit) consistent.{monochrome_rule}
- Before writing any panels, define `character_outfits`: ONE concrete fixed English outfit per on-page character, keyed by their exact character id (use the exact name for temporary roles). Follow the episode's explicit clothing first, then the supplied character clothing; if unspecified, choose one context-appropriate outfit ONCE. Specify top/outer layer, collar, sleeves, lower garment, footwear, colors or B&W tones, and recurring accessories; explicitly state absent jacket/tie when relevant.
- Repeat the SAME outfit details verbatim for each appearing character in every `scene_description_en`, and the same translated clothing in every `scene_description`. Never abbreviate this as "same clothes" or redesign clothing for a new camera angle or location. Wetness/dirt/folds may vary, but garments, layers, patterns and accessories must remain identical across all {req.panel_count} panels. Do not invent costume changes.
- Include `character_ids` for the known characters actually visible in each panel, including silent appearances. The shared outfit table does not mean every character appears in every panel.
- Reference-character constraint priority: Registered/reference characters (`character_ids`) take strict priority over temporary/unregistered roles (`temporary_people`) in every panel where they appear. Always place visible reference characters and their exact appearance/clothing traits ahead of temporary roles, and never omit a visible reference character's appearance constraints while keeping temporary role constraints.
- Self-contained environment & spatial geography in EVERY panel (never rely on prior-panel context): Each panel will be rendered independently without seeing previous panels. Whenever a panel continues in or connects to an environment introduced earlier on the page, DO NOT omit context for brevity — explicitly restate the full setting (indoor/outdoor location, time of day, weather/lighting, architectural landmarks such as glass revolving doors, lobby marble floor, VIP corridor, walls/windows), persistent ground/table props, and exact geographical/spatial layout (which side of a door/glass/room each person occupies, foreground/midground/background depth, relative distances, and facing directions) in BOTH `scene_description` and `scene_description_en`. Repeat these environmental and spatial anchors explicitly in every dependent panel.
- FIRST inventory ALL original clothing AND physical appearance descriptions in `character_appearance_quotes`, keyed by exact character id (use the exact source name for temporary or unregistered roles). This is a universal rule for EVERY episode and EVERY character, even when a description occurs only ONCE. Cover age, face, skin, body/build, hair/hairline, eyewear, clothing, fit, fabric, colors, and accessories; include all fragments when details are scattered over multiple clauses or sentences. It applies to any sentence structure or language: descriptions before/after a name, parenthetical profiles, colon lists, standalone sentences, and named temporary roles. Do not restrict extraction to a clothing-prefix pattern or a particular protagonist.
- Each `character_appearance_quotes` value is an array of exact contiguous excerpts copied from the episode prompt. Do not paraphrase, translate, shorten, merge separated passages into a fabricated quotation, or omit stated traits. Exclude unrelated story actions/settings and keep each person's excerpts associated with that person. An empty object is appropriate only when no physical/clothing descriptions exist. The server will reject quotations that are not present VERBATIM in the original prompt.
- Include ALL those exact excerpts in EVERY `scene_description` where that person is visible, alongside the scene action. Carry the original excerpts alongside faithful English visual direction in `scene_description_en` as well; never replace them with "same clothes", a bare name, or a pronoun. Do not change speaker names or dialogue text. Original quotation text must remain verbatim even for black-and-white styles; apply neutral tones only to the translated rendering directions.
- Keep a full recurring character-and-appearance phrase in `character_labels` when the source supplies one, and use that full phrase on every mention. This compatibility field does not replace the complete `character_appearance_quotes` inventory.
- Source phrases already extracted from this episode (authoritative literal text): {json.dumps(source_labels, ensure_ascii=False)}
- Appearance excerpts already found in this episode (supplement these with ALL other original appearance excerpts, including temporary roles): {json.dumps(source_quotes, ensure_ascii=False)}
- Cinematic visual tension & portrait anchoring:
  * Vary camera angles and framing dynamically across panels (mix Low-Angle, High-Angle, Over-the-Shoulder, Dutch Angle, Medium Close-Up, and Extreme Close-Up; avoid repeating flat "Medium Shot" with even bright lighting).
  * Build dramatic tension through lighting (high-contrast chiaroscuro, rim light, deep shadows), speed/impact lines, intense perspective foreshortening, and sharp physical gestures — NEVER by distorting faces into anime/cartoon caricatures.
  * Within the first 2–3 panels, give each lead `[Ref N]` character at least one clear front or three-quarter Medium Close-Up / Close-Up (avoid opening with only backs or distant wide shots) so the image model locks onto their real face immediately, and favor Close-Ups / Medium Close-Ups for key emotional beats.
- Output dialogue (`bubbles[].text`) strictly in {lang_name}, with ONLY the spoken or thought words (never prefix with speaker names or labels like '内心独白').
- Output `shot_type` and `scene_description` in {lang_name} so the author can review and edit them easily.
- Also output `shot_type_en` and `scene_description_en` in clear, vivid English visual terms (camera framing, character poses, facial expressions, outfit, setting, lighting) for the image generation model. Whenever a character has a `[Ref N]` tag above, include `[Ref N]` right after their name in `scene_description_en` (e.g. `Wang Peng [Ref 1] sits by the window`). Do NOT put dialogue text inside `scene_description_en`, and do NOT write art-style or bone/face-altering keywords (such as "manga style", "anime style", "sharp jaw", "sharp jawline", "chiseled jaw", "angular chin", "sharp facial contours", "sharp gaze", "piercing gaze", "sardonic smirk", "youthful face", "generic teenager", "hair clinging to forehead", or invented bangs/hairstyles) in `scene_description_en` — keep facial structure and hairline true to `[Ref N]` even in rain/drama, and convey emotion via posture, lighting, and subtle expression.
- Choose `sound_effect` only when an audible action occurs; quiet panels may use null.

Required panel count: EXACTLY {req.panel_count}, numbered 1 through {req.panel_count}.

Return PURE JSON strictly conforming to this schema (no markdown ticks or extra prose):
{{
  "title": "Comic title",
  "synopsis": "Brief 1-sentence summary",
  "character_outfits": {{"character_id_or_temporary_name": "Concrete fixed English clothing description, reused verbatim in every appearance"}},
  "character_labels": {{"character_id_or_temporary_name": "Exact full character-and-clothing phrase copied from the episode prompt"}},
  "character_appearance_quotes": {{"character_id_or_temporary_name": ["First exact appearance excerpt from the episode prompt", "Another exact excerpt, including details elsewhere in the source"]}},
  "panels": [
    {{
      "panel_number": 1,
      "phase": "Beat 1",
      "character_ids": ["exact visible character id"],
      "temporary_people": ["exact source names of visible temporary/unregistered roles"],
      "shot_type": "镜头景别（{lang_name}）",
      "shot_type_en": "Medium Shot",
      "scene_description": "本格画面描述（{lang_name}，供作者查看与微调）",
      "scene_description_en": "Detailed English visual direction for image generation (framing, pose, facial expression, outfit, setting, lighting)",
      "bubbles": [
        {{"speaker": "Exact character name or null", "kind": "speech", "text": "Spoken words only"}}
      ],
      "sound_effect": "Short onomatopoeia or null"
    }}
  ]
}}
"""

    user_prompt = f"""Episode Prompt: {req.prompt}
{char_context}
"""

    if api_key:
        client = None
        try:
            from .client_factory import create_genai_client
            from google.genai import types

            client, mode = create_genai_client(
                api_key=api_key,
                platform=getattr(req, "platform", None),
                project=getattr(req, "project_id", None),
                location=getattr(req, "location", "global")
            )
            model_name = req.model or "gemini-2.5-flash"

            response = client.models.generate_content(
                model=model_name,
                contents=[user_prompt],
                config=types.GenerateContentConfig(
                    system_instruction=system_prompt,
                    response_mime_type="application/json",
                    temperature=0.7
                )
            )

            if response.text:
                clean_json = response.text.strip()
                if clean_json.startswith("```json"):
                    clean_json = clean_json[7:]
                if clean_json.endswith("```"):
                    clean_json = clean_json[:-3]
                clean_json = clean_json.strip()

                data = json.loads(clean_json)
                panels = [PanelScript.model_validate(p) for p in data.get("panels", [])]
                # Store one authoritative wardrobe on every panel so saving,
                # composing, and standalone redraws keep the same clothing.
                outfits = data.get("character_outfits", {})
                if not isinstance(outfits, dict) or any(not isinstance(v, str) or not v.strip() for v in outfits.values()):
                    raise ValueError("The script model returned an invalid character_outfits table; retry storyboard generation.")
                if outfits:
                    panels = [PanelScript.model_validate({**p.model_dump(), "character_outfits": outfits}) for p in panels]
                if len(panels) != req.panel_count:
                    raise ValueError(f"Requested {req.panel_count} panels, but the script model returned {len(panels)}. Your existing storyboard was preserved; retry or change the count.")
                proposed_labels = data.get('character_labels', {})
                labels = source_character_labels(req.prompt, req.characters, proposed_labels if isinstance(proposed_labels, dict) else {})
                if 'character_appearance_quotes' not in data:
                    raise ValueError('分镜模型未返回人物外貌与衣着原文清单，已阻止返回缺少引用的分镜，请重新生成。')
                quotes, corrections = recover_character_appearance_quotes(req.prompt, req.characters, data['character_appearance_quotes'], panels)
                panels = apply_character_labels(panels, req.characters, req.prompt, labels)
                panels = apply_character_appearance_quotes(panels, req.characters, quotes)
                if corrections:
                    logger.info('Corrected %s appearance quotation/format issues locally; no additional model request.', corrections)
                return ScriptResponse(
                    appearance_corrections=corrections,
                    title=data.get("title", "漫画分镜"),
                    synopsis=data.get("synopsis", req.prompt),
                    panels=panels,
                )
        except Exception as e:
            # With credentials, a template must never masquerade as a new episode.
            raise RuntimeError(str(e).replace(api_key, "[REDACTED]")) from None
        finally:
            if client is not None:
                client.close()

        raise RuntimeError("The script model returned no usable storyboard.")

    # Fallback template
    lang_key = "zh" if req.language == "zh" else "en"
    template = FALLBACK_TEMPLATES[lang_key][0]
    
    # Customize template based on user prompt if provided
    title = f"{req.prompt[:12]}..." if len(req.prompt) > 12 else (req.prompt or template["title"])
    panels = []
    demo_panels = template["panels"] if req.panel_count == 4 else [
        {"panel_number": i, "phase": f"Beat {i}", "shot_type": "Medium Shot",
         "scene_description": (f"排版示例，第 {i} 格；配置密钥后按本集故事生成。" if req.language == "zh" else f"Layout example, panel {i}; configure a key to generate this story."),
         "speech_bubble": None, "sound_effect": None}
        for i in range(1, req.panel_count + 1)
    ]
    for p in demo_panels:
        panels.append(PanelScript(
            panel_number=p["panel_number"],
            phase=p["phase"],
            shot_type=p["shot_type"],
            scene_description=p["scene_description"],
            speech_bubble=p["speech_bubble"],
            sound_effect=p["sound_effect"]
        ))
        
    return ScriptResponse(
        title=title,
        synopsis=template["synopsis"],
        panels=panels,
        source="demo"
    )
