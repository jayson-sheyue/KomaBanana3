"""Shared page wardrobe directions for whole-page and independent panel rendering."""
import json
import re

from .models import CharacterRef, PanelScript

_ENV_SPATIAL_HINT = re.compile(
    r'白天|夜晚|夜里|深夜|凌晨|清晨|傍晚|黄昏|午后|雨夜|大雨|雨中|雨天|晴天|阳光|灯光|霓虹|月光|'
    r'大厦|写字楼|办公楼|大厅|大堂|走廊|通道|楼道|楼梯|电梯|旋转门|门口|门前|门外|门内|门边|窗边|窗外|'
    r'玻璃|内侧|外侧|地面|地板|大理石|台阶|广场|街道|街头|马路|包厢|教室|办公室|会议室|茶几|柜台|前台|桌面|'
    r'左侧|右侧|左边|右边|对面|身旁|身侧|身后|前方|背后|不远处|远处|前景|中景|背景|角落|'
    r'\b(?:daytime|night|nighttime|morning|afternoon|evening|dusk|dawn|rain|rainy|sunlight|lighting|neon|'
    r'building|lobby|hallway|corridor|elevator|revolving door|glass|interior|exterior|inside|outside|'
    r'entrance|doorway|marble|floor|street|sidewalk|office|classroom|room|counter|desk|window|'
    r'foreground|midground|background|nearby|beside|opposite|left|right|behind|facing)\b',
    re.I,
)
_CONSTRAINT_LINE_PREFIXES = (
    '人物外貌与衣着原文（',
    'Character appearance (',
    'Original appearance quote for ',
)


def character_appears(panel: PanelScript, character: CharacterRef, ref_number: int | None = None) -> bool:
    if panel.character_ids is not None:
        return character.id in panel.character_ids
    if any(b.speaker == character.name for b in panel.bubbles):
        return True
    scene = f'{panel.scene_description}\n{panel.scene_description_en}'
    if ref_number and f'[Ref {ref_number}]' in scene:
        return True
    name = character.name.strip()
    if not name:
        return False
    if name.isascii():
        return re.search(r'(?<!\w)' + re.escape(name) + r'(?!\w)', scene, re.I) is not None
    return name in scene


def wardrobe_prompt(panels: list[PanelScript], characters: list[CharacterRef]) -> str:
    """Choose one canonical table per page, never a different outfit per requested frame.

    New scripts repeat a concrete outfit table in each panel. Older drafts use the
    same first-appearance sources in every request, without another paid model call.
    Reference numbers are intentionally absent: single-panel portrait IDs are local.
    """
    ordered = sorted(panels, key=lambda p: p.panel_number)
    outfits = {}
    for panel in ordered:
        for key, value in panel.character_outfits.items():
            if value.strip():
                outfits.setdefault(key, value.strip())

    lines = [
        'Page wardrobe lock (applies to every panel, including independent redraws):',
        '- Use ONE identical outfit per character throughout this page. Keep garment type, layers, collar, sleeves, fastenings, fabric/pattern, colors or monochrome tones, trousers/skirt, shoes, and accessories unchanged.',
        '- The canonical wardrobe below takes precedence over conflicting clothing in individual scene directions or reference photos. Photos anchor facial identity; do not copy a different photo outfit.',
        '- Verbatim source character appearance locks, when provided, are the highest-priority clothing and age specification. Any translated or paraphrased outfit below must agree with those exact source labels.',
        '- Camera angle, lighting, pose, rain, dirt, and folds may change; they must not replace garments or add/remove a jacket, tie, or accessories. Do not print these directions as text.',
        '- Apply each entry ONLY when that character is already present in the scene; this table does not add cast members.',
    ]
    reference_number = 0
    for char in characters:
        if char.image_base64:
            reference_number += 1
        # Stable IDs take priority; temporary roles may be keyed by name instead.
        outfit = outfits.get(char.id) or outfits.get(char.name)
        if outfit:
            lines.append(f'- {char.name} (id={char.id}): FIXED OUTFIT = {outfit}')
            continue
        first = next((p for p in ordered if character_appears(p, char, reference_number if char.image_base64 else None)), None)
        source = (first.scene_description_en or first.scene_description) if first else ''
        source = re.sub(r'\[Ref \d+\]', '', source).strip()
        traits = char.role_description or char.role_description_en
        lines.append(
            f'- {char.name} (id={char.id}): Legacy wardrobe anchor. Extract ONLY clothing for this character from the sources below, not their action, setting, face, or other characters. Use clothing explicitly specified in this first appearance; otherwise use clothing from character traits. Reuse that exact outfit in every frame; ignore later conflicting clothes. '
            f'First appearance: {json.dumps(source, ensure_ascii=False)}; character traits: {json.dumps(traits, ensure_ascii=False)}.'
        )
    known = {key for char in characters for key in (char.id, char.name)}
    for key, outfit in outfits.items():
        if key not in known:
            lines.append(f'- {key}: FIXED OUTFIT = {outfit}')
    if not characters and not outfits and ordered:
        lines.append(f'- Recurring characters: establish clothing from this page opening and reuse it in every appearance: {json.dumps(ordered[0].scene_description_en or ordered[0].scene_description, ensure_ascii=False)}')
    return '\n'.join(lines)


def _contains_name(text: str, name: str) -> bool:
    clean = name.strip()
    if not clean:
        return False
    if clean.isascii():
        return re.search(r'(?<!\w)' + re.escape(clean) + r'(?!\w)', text, re.I) is not None
    return clean in text


def _actor_aliases(name: str) -> list[str]:
    clean = name.strip()
    if not clean:
        return []
    short = re.sub(r'^(?:少年|少女|青年|中年|老年|成年|幼年|童年)', '', clean)
    return [clean, short] if short and short != clean else [clean]


def spatial_context_prompt(panel: PanelScript, page_panels: list[PanelScript], characters: list[CharacterRef]) -> str:
    """Carry forward established environment & spatial orientation for independent panel rendering."""
    preceding = sorted((p for p in page_panels if p.panel_number < panel.panel_number), key=lambda p: p.panel_number)
    if not preceding:
        return ''

    by_id = {c.id: c for c in characters}
    if panel.character_ids is not None:
        present_ids = set(panel.character_ids)
    else:
        present_ids = {c.id for c in characters if character_appears(panel, c)}

    absent_names: set[str] = set()
    for char in characters:
        if char.id not in present_ids:
            absent_names.update(_actor_aliases(char.name))

    current_temp = set(panel.temporary_people or [])
    current_scene = f'{panel.scene_description}\n{panel.scene_description_en}'
    for prev in preceding:
        for role in (prev.temporary_people or []):
            if role and role not in current_temp and not _contains_name(current_scene, role):
                absent_names.update(_actor_aliases(role))
        for key in (prev.character_appearance_quotes or {}):
            if key not in by_id and key not in current_temp and not _contains_name(current_scene, key):
                absent_names.update(_actor_aliases(key))

    selected: list[tuple[int, str]] = []
    seen_clauses: set[str] = set()
    for prev in preceding:
        raw_lines = [
            ln.strip()
            for ln in (prev.scene_description or '').splitlines()
            if ln.strip() and not ln.strip().startswith(_CONSTRAINT_LINE_PREFIXES)
        ]
        if not raw_lines and prev.scene_description_en:
            raw_lines = [
                ln.strip()
                for ln in prev.scene_description_en.splitlines()
                if ln.strip() and not ln.strip().startswith(_CONSTRAINT_LINE_PREFIXES)
            ]
        text = re.sub(r'\[Ref \d+\]', '', ' '.join(raw_lines))
        for raw_clause in re.split(r'[。！？!?\n，,；;]+', text):
            clause = raw_clause.strip()
            if len(clause) < 4 or not _ENV_SPATIAL_HINT.search(clause):
                continue
            if any(_contains_name(clause, absent) for absent in absent_names):
                continue
            if clause in current_scene or clause in seen_clauses:
                continue
            seen_clauses.add(clause)
            selected.append((prev.panel_number, clause))

    if not selected:
        return ''
    selected = selected[-6:]
    lines = [
        'Preceding environment & spatial geography context (for panels continuing an earlier scene — preserve consistent time of day, lighting, architectural landmarks, and relative layout; ignore only if this shot clearly moves to a brand-new setting, and NEVER introduce absent characters):',
        *[f'- From Panel {panel_num}: {clause}' for panel_num, clause in selected],
    ]
    return '\n'.join(lines)
