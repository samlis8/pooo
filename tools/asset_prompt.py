"""Compile and check the same asset brief for inventory, preview and execution."""
import re

if __package__:
    from . import visual_style
else:
    import visual_style


KINDS = {'characters': 'character', 'locations': 'scene', 'props': 'prop', 'shots': 'keyframe'}
LABELS = {'character': '人物定妆', 'expression': '人物表情', 'scene': '场景',
          'prop': '道具', 'keyframe': '关键帧'}


def selected_style(item, style):
    """A manifest may quote complete parts of the approved style in source order."""
    prefix = visual_style.MARK
    original = item['prompt'].strip()
    if not original.startswith(prefix) or original.startswith(prefix + style + '\n'):
        return style
    selected = original[len(prefix):].partition('\n')[0]

    def phrases(text):
        parts = re.split(r'[，,、。；;！!?？\n]+|\.(?=\s|$)', text)
        return [part.strip() for part in parts if part.strip()]

    source = iter(phrases(style))
    chosen = phrases(selected)
    if not chosen or any(part not in source for part in chosen):
        raise ValueError(f'{item["id"]}: conflicting visual style in prompt')
    return selected


def contains(body, term, positive=False):
    # ASCII words such as "bus" must not match "busy". CJK needs no spaces.
    left = r'(?<![a-z0-9])' if re.match('[a-z0-9]', term, re.I) else ''
    right = r'(?![a-z0-9])' if re.search('[a-z0-9]$', term, re.I) else ''
    for match in re.finditer(left + re.escape(term) + right, body, re.I):
        if not positive or not re.search(r'(?:没有|不要|禁止|不出现|不含|无|\bno|\bwithout)\s*$',
                                         body[:match.start()], re.I):
            return True
    return False


def compile_prompt(item, body, style='', linked=False):
    key = item['id']
    default = KINDS.get(item['target'].split('/')[0])
    kind = item.get('kind', default)
    if (item['role'] == 'boundary') != (default == 'keyframe'):
        raise ValueError(f'{key}: wrong boundary role')
    if not default or not (kind == default or (default == 'character' and kind == 'expression')):
        raise ValueError(f'{key}: kind {kind!r} conflicts with {item["target"]}')
    layout = item.get('layout', 'custom')
    if layout != 'custom' and (kind, layout) not in (('character','turnaround'), ('prop','isolated')):
        raise ValueError(f'{key}: incompatible layout for {kind}')
    if not isinstance(body, str):
        raise ValueError(f'{key}: expected text prompt')
    body = body.strip()
    scoped = selected_style(item, style) if linked else style
    if scoped:
        prefix = visual_style.MARK + scoped + '\n'
        if body.startswith(prefix):
            body = body[len(prefix):].strip()
        elif scoped != style and body.startswith(style):
            raise ValueError(f'{key}: conflicting visual style in prompt')
        elif body == scoped or (body.startswith(scoped) and body[len(scoped)] in '。\n，,；;'):
            body = body[len(scoped):].lstrip('。\n，,；; ')
    if visual_style.MARK in body:
        raise ValueError(f'{key}: conflicting visual style in prompt')
    warnings = []
    if not body:
        raise ValueError(f'{key}: empty prompt after style')

    required = item.get('required_terms', [])
    avoid = item.get('avoid_terms', [])
    for field, terms in [('required_terms',required), ('avoid_terms',avoid)]:
        if not isinstance(terms, list) or any(not isinstance(t,str) or not t.strip() for t in terms):
            raise ValueError(f'{key}: {field} must be a list of nonempty terms')
    if 'subject' in item:
        subject = item['subject']
        if not isinstance(subject,str) or not subject.strip():
            raise ValueError(f'{key}: missing subject')
        required = [subject, *required]
    else:
        warnings.append('缺少 subject，仅可预览。请在新清单补齐主体后重新报价。')
    for term in required:
        if not contains(body, term.strip(), positive=True):
            raise ValueError(f'{key}: missing subject or required term in prompt: {term}')

    prompt = visual_style.prompt(scoped, body) if linked and scoped else '\n'.join(filter(None, [scoped, body]))
    for term in avoid:
        if contains(prompt,term.strip()):
            raise ValueError(f'{key}: forbidden prompt term: {term}')
    return kind, prompt, warnings
