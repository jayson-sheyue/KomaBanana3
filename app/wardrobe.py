"""Shared page wardrobe directions for whole-page and independent panel rendering."""
import json
import re

from .models import CharacterRef, PanelScript


def character_appears(panel: PanelScript, character: CharacterRef, ref_number: int | None = None) -> bool:
    if character.id in (panel.character_ids or []):
        return True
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
