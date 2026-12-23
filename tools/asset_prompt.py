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

# The same text passes through preparation, quotation and execution.
TURNAROUND = (
    '同一人全身三视图，正、侧、背平视等比并排。保留设定头身比，髋、膝、踝在各视图分别等高，'
    '髋到膝、膝到踝两段长度清晰，双脚落在同一基线。头顶和鞋底均留空，空间不足时整体等比缩小。'
    '三视图为同一套衣服、同一穿法。按设定固定肩线落点，门襟开合、袖口状态和下摆高度逐一对应。',
    'Full-body turnaround, front, side and back at eye level. Preserve the designed proportions. '
    'Align hips, knees and ankles across views, with distinct thighs and shins, feet on one baseline. '
    'Scale each figure uniformly to leave room above the head and below the shoes. '
    'Keep the same outfit and fit. Match shoulder placement, closures, cuff state and hem height in every view.')
ISOLATED = (
    '画风仅用于物件本身。单件居中，轮廓完整。背景为一整片无缝纯色，连续铺满画布四边和四角，'
    '物件外的全部留白与画面边缘同色。',
    'Apply the style to the object alone. Center one complete silhouette. A single seamless flat '
    'background color fills all negative space to all four edges and corners of the canvas.')


def layout_cue(item, kind, body, ratio, warnings):
    layout = item.get('layout')
    if 'layout' in item:
        allowed = {'character': 'turnaround', 'prop': 'isolated'}
        if layout != 'custom' and (kind not in allowed or layout != allowed[kind]):
            raise ValueError(f'{item["id"]}: incompatible layout for {kind}')
    else:
        # Keep the intended framing even if a recipe replaces the descriptive text.
        text = item['prompt'] + '\n' + body
        if kind == 'character' and any(contains(text, term, positive=True) for term in
                ('全身三视图', '全身正侧背三视图', 'full-body turnaround', 'full body turnaround',
                 'full-body three-view', 'full body three-view')):
            layout = 'turnaround'
        elif kind == 'prop' and any(contains(text, term, positive=True) for term in
                ('单件静物', 'isolated prop', 'isolated object')):
            layout = 'isolated'
    language = 0 if re.search(r'[\u4e00-\u9fff]', body) else 1
    if layout == 'turnaround':
        brief = body.removesuffix(TURNAROUND[language])
        if re.search(r'外套|夹克|大衣|\b(?:coat|jacket)\b', brief, re.I) and not re.search(
                r'双肩|两肩|肩线|肩缝|露肩|滑肩|斜肩|单肩|落肩|肩头|shoulder seams?|both shoulders|off.the.shoulder', brief, re.I):
            warnings.append('请明确外套在双肩的穿法，区分敞开门襟和衣领滑落。')
        if isinstance(ratio, str) and re.fullmatch(r'\d+:\d+', ratio):
            width, height = map(int, ratio.split(':'))
            if width <= height:
                warnings.append('三视图在方形或竖幅上可能挤压身形。建议横幅，或改用单视角。')
        return TURNAROUND[language]
    if layout == 'isolated':
        if re.search(r'街景|画中画|背景板|相框|street scene|picture.in.picture|backdrop panel', body, re.I):
            warnings.append('单件静物描述中出现了环境或边框，请检查纯色背景能否覆盖整幅画面。')
        return ISOLATED[language]
    return ''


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


def compile_prompt(item, body, style='', linked=False, ratio=None):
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
    warnings = []
    cue = layout_cue(item, kind, body, ratio, warnings)
    if cue:
        body = body.removesuffix(cue).strip()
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

    if kind in ('character','scene','prop'):
        if re.search(r'表情|\bfacial expressions?\b', scoped, re.I):
            warnings.append('风格中含混合表情描述，请确认是否适用于该资产。')
    if kind in ('scene','prop'):
        for clause in SEPARATOR.split(body):
            if EXPRESSION.fullmatch(clause.strip()):
                raise ValueError(f'{key}: unexpected expression cue: {clause}')
    if cue:
        body += '\n' + cue
    prompt = visual_style.prompt(scoped, body) if linked and scoped else '\n'.join(filter(None, [scoped, body]))
    for term in avoid:
        if contains(prompt,term.strip()):
            raise ValueError(f'{key}: forbidden prompt term: {term}')
    return kind, prompt, warnings
