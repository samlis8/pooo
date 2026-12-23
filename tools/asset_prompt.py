"""Compile and check the same asset brief for inventory, preview and execution."""
import re

if __package__:
    from . import visual_style
else:
    import visual_style


KINDS = {'characters': 'character', 'locations': 'scene', 'props': 'prop', 'shots': 'keyframe'}
LABELS = {'character': '人物定妆', 'expression': '人物表情', 'scene': '场景',
          'prop': '道具', 'keyframe': '关键帧'}

# Remove only self-contained performance directions. Never discard the rest of
# a mixed clause (it may carry an approved medium, palette or likeness lock).
EXPRESSION = re.compile(
    r'(?:人物|角色|面部|脸部)?(?:夸张|丰富|生动|喜剧|搞笑|卡通|的|式|化|面部)*表情(?:夸张|丰富|生动)?'
    r'|(?:(?:exaggerated|expressive|comic|comedic|cartoon|facial|character) )*expressions?', re.I)
SEPARATOR = re.compile(r'([，,、。；;！!?？\n]+|\.(?=\s|$))')


def neutral_style(style):
    parts = SEPARATOR.split(style)
    if not any(EXPRESSION.fullmatch(part.strip()) for part in parts[::2]):
        return style
    kept = []
    for i in range(0, len(parts), 2):
        if parts[i].strip() and not EXPRESSION.fullmatch(parts[i].strip()):
            if kept:
                kept.append(parts[i-1])
            kept.append(parts[i])
    return ''.join(kept).strip()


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
    if not isinstance(body, str):
        raise ValueError(f'{key}: expected text prompt')
    body = body.strip()
    scoped = neutral_style(style) if kind in ('character','scene','prop') else style
    if visual_style.MARK in body:
        for approved in (style, scoped):
            prefix = visual_style.MARK + approved + '\n'
            if approved and body.startswith(prefix):
                body = body[len(prefix):].strip()
                break
        if visual_style.MARK in body:
            raise ValueError(f'{key}: conflicting visual style in prompt')
    elif style and body.startswith(style) and (body == style or body[len(style)] in '。\n，,；;'):
        body = body[len(style):].lstrip('。\n，,；; ')
    if not body:
        raise ValueError(f'{key}: empty prompt after style')

    warnings = []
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

    if kind in ('character','scene','prop'):
        if re.search(r'表情|\bfacial expressions?\b', scoped, re.I):
            warnings.append('风格中含混合表情描述，请确认是否适用于该资产。')
    if kind in ('scene','prop'):
        for clause in SEPARATOR.split(body):
            if EXPRESSION.fullmatch(clause.strip()):
                raise ValueError(f'{key}: unexpected expression cue: {clause}')
    prompt = visual_style.prompt(scoped, body) if linked and scoped else '\n'.join(filter(None, [scoped, body]))
    for term in avoid:
        if contains(prompt,term.strip()):
            raise ValueError(f'{key}: forbidden prompt term: {term}')
    return kind, prompt, warnings
