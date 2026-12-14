"""Dialogue migration and lettering cleanup; speaker metadata is never page text."""
import re

THOUGHT = re.compile(r'内心独白|心理活动|心想|内心|thought|thinking|inner\s+(?:voice|monologue)|internal\s+monologue', re.I)
META_LABELS = r'内心独白|心理活动|心想|内心|对白|台词|对话|thought|thinking|inner\s+(?:voice|monologue)|internal\s+monologue|dialogue'
# A label needs a colon or enclosing brackets. Words such as “thoughtful” or
# “内心的想法” can be genuine dialogue and must not be shortened.
META_PREFIX = re.compile(r'^\s*(?:[（(【\[]\s*(?:' + META_LABELS + r')\s*[）)】\]]\s*[：:]?|(?:' + META_LABELS + r')\s*[：:])\s*', re.I)



def clean_balloon_text(text, speaker=None):
    text = str(text or '').strip()
    for _ in range(4):
        previous = text
        if len(text) > 1 and (text[0], text[-1]) in (('“','”'),('「','」'),('"','"')):
            text = text[1:-1].strip()
        if speaker:
            text = re.sub(r'^\s*' + re.escape(speaker) + r'\s*(?:[（(【\[][^）)】\]]{0,20}[）)】\]])?\s*[：:]\s*', '', text)
        text = META_PREFIX.sub('', text)
        if text == previous:
            break
    if len(text) > 1 and (text[0], text[-1]) in (('“','”'),('「','」'),('"','"')):
        text = text[1:-1].strip()
    return text


def legacy_bubbles(text):
    bubbles = []
    for line in str(text or '').splitlines():
        line = line.strip()
        if not line:
            continue
        kind = 'thought' if THOUGHT.search(line.split('：',1)[0].split(':',1)[0]) else 'speech'
        speaker = None
        match = re.match(r'^([^：:\n]{1,24})[：:]\s*(.*)$', line)
        if match:
            label, body = match.groups()
            if label.strip() in ('旁白','场外说明','Narrator','Caption'):
                continue
            if THOUGHT.search(label):
                kind = 'thought'
            label = re.sub(r'[（(【\[].*?[）)】\]]', '', label).strip()
            if not re.fullmatch(META_LABELS, label, re.I):
                speaker = label or None
            line = body
        text = clean_balloon_text(line, speaker)
        if text:
            bubbles.append({'speaker':speaker,'kind':kind,'text':text})
    return bubbles
