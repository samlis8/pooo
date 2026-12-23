"""Keep visual decisions outside the production schema."""
import json
from hashlib import sha256

KEY = 'visual-style'
MARK = '【视觉风格】'


def decision(folder, project, mode):
    style = project['visual_style']
    if not style.strip():
        raise ValueError('missing visual style')
    if mode == 'confirm':
        receipt = json.loads((folder/'delivery-check.json').read_text())
        previous = json.loads((folder/(KEY+'.json')).read_text())
        if (receipt['stage'] != 'story' or receipt['status'] != 'pending_style'
                or previous != dict(source='recommended', status='pending', text=style)
                or any(sha256((folder/(k+'.json')).read_bytes()).hexdigest() != receipt['sha256'][k]
                       for k in ('project', 'story', KEY))):
            raise ValueError('confirm the unchanged pending story only')
    return dict(source='specified' if mode == 'specified' else 'recommended',
                status='pending' if mode == 'recommend' else 'confirmed', text=style)


def confirmed(record, project):
    if record is None:
        raise ValueError('confirm visual style before creative storyboarding: choose the original look '
                         'or another style and deliver story with --style specified or --style confirm')
    if (record['status'] != 'confirmed' or record['source'] not in ('specified','recommended')
            or not record['text'].strip() or record['text'] != project['visual_style']):
        raise ValueError('pending or inconsistent visual style')
    return record['text']


def prompt(style, body):
    prefix = MARK + style + '\n'
    if MARK in body:
        if not body.startswith(prefix) or MARK in body[len(prefix):]:
            raise ValueError('conflicting visual style in prompt')
        return body
    return prefix + body
