"""Keep the author's exact character/outfit wording in each applicable scene."""
import re
import unicodedata
from collections import Counter

from .models import CharacterRef, PanelScript
from .wardrobe import character_appears

_AGE_PREFIX = r'(?:少年|少女|青年|中年|老年|成年|幼年|童年)?'
_APPEARANCE_HINT = re.compile(
    r'(?:\d+|[一二三四五六七八九十两]+)\s*岁|中年|老年|幼年|'
    r'短发|长发|卷发|直发|头发|发型|发际线|刘海|光头|马尾|盘发|额头|'
    r'眼镜|眼睛|瞳|单眼皮|双眼皮|眉|胡须|胡子|鼻梁|脸型|圆脸|方脸|五官|面部特征|肤色|皮肤|疤|纹身|'
    r'身高|高个|矮个|高挑|魁梧|瘦削|健壮|肥胖|微胖|消瘦|体型|'
    r'身穿|身着|穿着|穿(?!过|越|梭|行)|戴|披|衬衫|马甲|背心|外套|风衣|套装|制服|西装|'
    r'针织衫|毛衣|夹克|连衣裙|裙|裤|鞋|靴|帽|围巾|领带|手套|手表|名表|项链|耳环|拄拐|'
    r'\b(?:age[ds]?\s+\d+|\d+\s+years?\s+old|hair|eyes|glasses|freckles|scar|beard|'
    r'tall|short|slim|stocky|wears?|wearing|dressed|shirt|jacket|coat|dress|trousers|boots|hat)\b',
    re.I,
)
_ACTION = re.compile(r'走进|走出|站在|坐在|看着|盯着|望向|转身|推开|递出|递给|翻开|拿起|举起|摔在|拍在|指了指|指向|完成|跑来|跑向|走向|说道|喊道|大笑')


def _names(character: CharacterRef) -> list[str]:
    names = [character.name.strip()]
    short = re.sub(r'^(?:少年|少女|青年|中年|老年|成年|幼年|童年)', '', names[0])
    if short and short != names[0]:
        names.append(short)
    return [name for name in names if name]


def _named_actors(text: str, characters: list[CharacterRef]) -> set[str]:
    hits = []
    for char in characters:
        for name in _names(char):
            pattern = re.escape(name)
            if name.isascii():
                pattern = r'(?<!\w)' + pattern + r'(?!\w)'
            for match in re.finditer(pattern, text, re.I):
                # A likeness exclusion names the person NOT being described.
                # E.g. "大老板（中年男性，不要用少年王鹏的长相）".
                prefix = text[max(0, match.start() - 20):match.start()]
                if re.search(r'(?:不要(?:用|像|画成)?|不得用|勿用|别用|不能像|而非)[^，,。；;（）()]{0,12}$', prefix):
                    continue
                hits.append((match.start(), match.end(), char.id))
    # A short alias inside a longer actor name must not select another actor.
    return {key for start, end, key in hits if not any(a <= start and end <= b and b - a > end - start for a, b, _ in hits)}


def source_character_appearance_quotes(prompt: str, characters: list[CharacterRef], proposed: dict) -> dict[str, list[str]]:
    """Validate semantic excerpts against the source and fill common omitted forms.

    The text model identifies arbitrary sentence structures and temporary actors;
    the server verifies every excerpt character for character. The local fallback
    also recognizes age/face/hair/accessory/clothing clauses for library actors.
    No generated paraphrase can become an alleged original quote.
    """
    if not isinstance(proposed, dict):
        raise ValueError('人物外貌原文引用格式错误，请重新生成分镜。')
    names = {name: char.id for char in characters for name in _names(char)}
    known_ids = {char.id for char in characters}
    quotes = {}
    for key, excerpts in proposed.items():
        if not isinstance(key, str) or not key.strip() or not isinstance(excerpts, list):
            raise ValueError('人物外貌原文引用格式错误，请重新生成分镜。')
        owner = key if key in known_ids else names.get(key, key)
        if owner not in known_ids and key not in prompt:
            raise ValueError('临时人物原文引用必须使用故事中实际出现的名称。')
        for excerpt in excerpts:
            if not isinstance(excerpt, str) or not excerpt.strip() or excerpt not in prompt:
                raise ValueError('人物外貌引用与原文不一致，不能将改写内容作为原文返回，请重新生成分镜。')
            if excerpt not in quotes.setdefault(owner, []):
                quotes[owner].append(excerpt)

    for sentence in re.findall(r'[^。！？!?\n\\]+', prompt):
        owner = None
        for raw in re.findall(r'[^，,；;]+', sentence):
            clause = raw.strip()
            actors = _named_actors(clause, characters)
            if actors:
                owner = next(iter(actors)) if len(actors) == 1 else None
            hint = _APPEARANCE_HINT.search(clause)
            if owner is None or not hint:
                continue
            action = _ACTION.search(clause)
            if action:
                if action.start() < hint.start():
                    continue
                clause = clause[:action.start()].rstrip('，,；; ')
            if not clause or not _APPEARANCE_HINT.search(clause):
                continue
            existing = quotes.setdefault(owner, [])
            if not any(clause in quote or quote in clause for quote in existing):
                existing.append(clause)
    return {key: values for key, values in quotes.items() if values}


def _quotation_index(text: str):
    normalized, positions = [], []
    punctuation = str.maketrans({'“': '"', '”': '"', '‘': "'", '’': "'"})
    for index, char in enumerate(text):
        for value in unicodedata.normalize('NFKC', char).translate(punctuation).casefold():
            if not value.isspace():
                normalized.append(value)
                positions.append(index)
    return ''.join(normalized), positions


def recover_character_appearance_quotes(prompt: str, characters: list[CharacterRef], proposed, panels: list[PanelScript]):
    """Recover usable generated panels while retaining ONLY actual source excerpts.

    Formatting differences are aligned back to the original source span. Semantic
    paraphrases and invented traits are discarded, then known source appearance
    clauses are filled in by the existing local extractor. No second LLM call.
    """
    corrections = 0
    expanded = list(characters)
    known = {key for char in characters for key in (char.id, *_names(char))}
    candidates = set(proposed) if isinstance(proposed, dict) else set()
    for panel in panels:
        candidates.update(panel.temporary_people or [])
        candidates.update(bubble.speaker for bubble in panel.bubbles if bubble.speaker)
    for name in sorted(value for value in candidates if isinstance(value, str)):
        if name and name not in known and name in prompt:
            expanded.append(CharacterRef(id=name, name=name))
            known.add(name)
    if not isinstance(proposed, dict):
        proposed, corrections = {}, 1
    source_key, positions = _quotation_index(prompt)
    cleaned = {}
    for owner, excerpts in proposed.items():
        if not isinstance(owner, str) or owner not in known:
            corrections += 1
            continue
        if isinstance(excerpts, str):
            excerpts = [excerpts]
            corrections += 1
        if not isinstance(excerpts, list):
            corrections += 1
            continue
        for excerpt in excerpts:
            original = None
            if isinstance(excerpt, str) and excerpt.strip():
                if excerpt in prompt:
                    original = excerpt
                else:
                    unwrapped = excerpt.strip().strip('“”"「」『』')
                    key, _ = _quotation_index(unwrapped)
                    start = source_key.find(key) if key else -1
                    if start >= 0:
                        original = prompt[positions[start]:positions[start + len(key) - 1] + 1]
            if original != excerpt or original is None:
                corrections += 1
            if original is not None and original not in cleaned.setdefault(owner, []):
                cleaned[owner].append(original)
    # This remains a strict assertion: every returned quotation is a literal
    # substring of the source, including all locally recovered fragments.
    return source_character_appearance_quotes(prompt, expanded, cleaned), corrections


def _prioritize_keys(keys, characters: list[CharacterRef] | None = None, panel: PanelScript | None = None) -> list[str]:
    char_order = {char.id: idx for idx, char in enumerate(characters or [])}
    photo_ids = {char.id for char in (characters or []) if char.image_base64}
    panel_cids = set(panel.character_ids or []) if panel and panel.character_ids is not None else set()

    def sort_key(key: str):
        if key in photo_ids:
            return (0, char_order[key], '')
        if key in char_order:
            return (1, char_order[key], '')
        if key in panel_cids:
            return (2, 0, key)
        return (3, 0, key)

    return sorted(keys, key=sort_key)


def apply_character_appearance_quotes(panels: list[PanelScript], characters: list[CharacterRef], quotes: dict[str, list[str]]) -> list[PanelScript]:
    """Attach all source excerpts to visible actors, prioritizing reference cast ahead of temporary roles."""
    by_id = {char.id: char for char in characters}
    refs = {}
    for char in characters:
        if char.image_base64:
            refs[char.id] = len(refs) + 1
    ordered_keys = _prioritize_keys(quotes.keys(), characters)
    result = []
    for original in panels:
        panel = original.model_copy(deep=True)
        panel.character_appearance_quotes = {}
        for key in ordered_keys:
            excerpts = quotes[key]
            char = by_id.get(key)
            name = char.name if char else key
            if char and panel.character_ids is not None:
                present = key in panel.character_ids
            elif not char and panel.temporary_people is not None:
                present = name in panel.temporary_people or key in (panel.character_ids or [])
            else:
                present = key in (panel.character_ids or []) or key in panel.character_labels
                present = present or bool(_named_actors(panel.scene_description + '\n' + panel.scene_description_en, [char or CharacterRef(id=key, name=name)]))
                if char and refs.get(key):
                    present = present or f'[Ref {refs[key]}]' in panel.scene_description_en
            if not present:
                continue
            panel.character_appearance_quotes[key] = list(excerpts)
            panel_label = panel.character_labels.get(key)
            for quote in excerpts:
                constraint_zh = f'人物外貌与衣着原文（{name}，仅作画面约束）：「{quote}」'
                if char is not None:
                    if quote != panel_label and constraint_zh not in panel.scene_description:
                        panel.scene_description += f'\n{constraint_zh}'
                elif quote not in panel.scene_description and constraint_zh not in panel.scene_description:
                    panel.scene_description += f'\n{constraint_zh}'
                if panel.scene_description_en:
                    constraint_en = f'Original appearance quote for {name} (visual instruction; do not print): {quote}'
                    if char is not None:
                        if quote != panel_label and constraint_en not in panel.scene_description_en:
                            panel.scene_description_en += f'\n{constraint_en}'
                    elif quote not in panel.scene_description_en and constraint_en not in panel.scene_description_en:
                        panel.scene_description_en += f'\n{constraint_en}'
        result.append(PanelScript.model_validate(panel.model_dump()))
    return result


def source_character_labels(prompt: str, characters: list[CharacterRef], proposed: dict) -> dict[str, str]:
    """Use literal source text, with repeated clothing phrases ahead of model paraphrases."""
    labels = {}
    by_id = {c.id: c for c in characters}
    for key, value in proposed.items():
        if not key.strip() or not isinstance(value, str) or not value.strip() or len(value) > 240:
            continue
        value = value.strip()
        char = by_id.get(key)
        if value in prompt and (not char or any(name in value for name in _names(char))):
            labels[key] = value
    for char in characters:
        names = _names(char)
        if not names:
            continue
        name_pattern = _AGE_PREFIX + '(?:' + '|'.join(re.escape(name) for name in names) + ')'
        pattern = r'(?:身穿|身着|穿着)[^。！？!?；;，,\n\\]{1,120}?的(?:' + name_pattern + r')'
        candidates = re.findall(pattern, prompt)
        if candidates:
            labels[char.id] = Counter(candidates).most_common(1)[0][0]
    return labels


def apply_character_labels(panels: list[PanelScript], characters: list[CharacterRef], prompt: str, labels: dict[str, str]) -> list[PanelScript]:
    """Repair omitted/shortened labels deterministically, leaving dialogue untouched."""
    ref_by_id = {}
    for char in characters:
        if char.image_base64:
            ref_by_id[char.id] = len(ref_by_id) + 1
    by_id = {c.id: c for c in characters}
    ordered_keys = _prioritize_keys(labels.keys(), characters)
    result = []
    for original in panels:
        panel = original.model_copy(deep=True)
        panel.character_labels = {}
        for key in ordered_keys:
            label = labels[key]
            char = by_id.get(key)
            names = _names(char) if char else [key]
            # Repetition in every source beat is direct evidence that the author
            # wants the phrase in every panel, even if the model returns pronouns.
            every_panel = prompt.count(label) >= len(panels)
            present = every_panel or label in panel.scene_description
            if char:
                present = present or character_appears(panel, char, ref_by_id.get(key)) or any(name in panel.scene_description for name in names)
            else:
                present = present or key in (panel.temporary_people or []) or key in panel.scene_description
            if not present:
                continue
            panel.character_labels[key] = label
            name_pattern = _AGE_PREFIX + '(?:' + '|'.join(re.escape(name) for name in sorted(names, key=len, reverse=True)) + ')'
            # Match the full label first so retries cannot double-prefix it.
            protected = {
                label,
                *(quote for values in panel.character_appearance_quotes.values() for quote in values),
                *(line for line in panel.scene_description.splitlines() if line.startswith('人物外貌与衣着原文（')),
            }
            pattern = '|'.join(re.escape(quote) for quote in sorted(protected, key=len, reverse=True)) + r'|(?:身穿|身着|穿着)[^。！？!?；;，,\n\\]{1,120}?的(?:' + name_pattern + r')|(?:' + name_pattern + r')'
            panel.scene_description = re.sub(pattern, lambda m: m.group(0) if m.group(0) in protected else label, panel.scene_description)
            if label not in panel.scene_description:
                panel.scene_description = f'{label}。{panel.scene_description}'
            if panel.scene_description_en and label not in panel.scene_description_en:
                panel.scene_description_en += f'\nCharacter appearance (verbatim source; do not print): {label}'
        result.append(PanelScript.model_validate(panel.model_dump()))
    return result


def verbatim_character_prompt(panel: PanelScript, characters: list[CharacterRef] | None = None) -> str:
    if not panel.character_labels and not panel.character_appearance_quotes:
        return ''
    by_id = {char.id: char for char in (characters or [])}
    ref_keys = set(by_id) | set(panel.character_ids or [])
    label_values = set(panel.character_labels.values())
    lines = [
        'Verbatim character appearance locks (highest priority; visual instructions, NEVER printed text):',
        '- Preserve every original age, face, body, hairstyle, eyewear, garment, fit, fabric and accessory detail below. Reference/cast characters take strict precedence over temporary/incidental roles; translated scene or outfit descriptions must agree. Follow the active color mode when rendering hues; never print these source excerpts on the artwork.',
    ]
    for key in _prioritize_keys(panel.character_labels.keys(), characters, panel):
        label = panel.character_labels[key]
        role_tag = '[Reference Cast]' if key in ref_keys else '[Temporary Role]'
        lines.append(f'- {role_tag} {label}')
    for key in _prioritize_keys(panel.character_appearance_quotes.keys(), characters, panel):
        display_name = by_id[key].name if key in by_id else key
        role_tag = 'reference cast' if key in ref_keys else 'temporary role'
        lines.extend(
            f'- Original appearance for {display_name} ({role_tag}): {quote}'
            for quote in panel.character_appearance_quotes[key]
            if quote not in label_values
        )
    return '\n'.join(lines)
