"""Prepare local asset candidates, or register a separately approved image selection."""
import argparse
import hashlib
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path
from urllib.parse import urlsplit

if __package__:
    from . import reference_transport as transport
    from . import validate, visual_style as visual, asset_prompt
    from .asset_review import review
else:
    import reference_transport as transport
    import validate, visual_style as visual, asset_prompt
    from asset_review import review


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def digest(path):
    with path.open('rb') as stream:
        h = hashlib.sha256()
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            h.update(block)
        return h.hexdigest()


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def write(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    require(read(path) == data, 'readback mismatch')


def upstream(folder):
    if not folder:
        return {}, {}
    keys = ('project', 'story', 'story-timed', 'storyboard', 'direction', 'editorial-timeline', 'handoff', visual.KEY)
    files = {k: folder / (k+'.json') for k in keys if (folder / (k+'.json')).is_file()}
    hashes = {k: digest(f) for k, f in files.items()}
    if (folder / 'delivery-check.json').exists():
        receipt = read(folder / 'delivery-check.json')
        require(receipt['stage'] == 'direction' and receipt['status'] == 'ready' and
                receipt['sha256'] == hashes and set(receipt['files']) == set(files), 'unverified direction')
    data = {k: read(f) for k, f in files.items()}
    if visual.KEY in data:
        visual.confirmed(data[visual.KEY], data['project'])
    schema = read(validate.SCHEMA)
    for k in ('project', 'story', 'storyboard', 'direction'):
        validate.validate_shape(data[k], schema['$defs'][k], schema)
    story = data.get('story-timed', data['story'])
    validate.validate_board_links(data['project'], story, data['storyboard'])
    validate.validate_direction_links(story, data['storyboard']['shots'], data['direction'])
    return data, hashes


def targets(data):
    result = {kind+'/'+item['id']: item for kind in ('characters','locations','props')
              for item in data['project'][kind]}
    for shot in data['storyboard']['shots']:
        for frame in shot['keyframes']:
            result['shots/'+shot['id']+'/'+frame['moment']] = frame
    return result


def extract(source, item, dest):
    args = ['ffmpeg', '-nostdin', '-v', 'error', '-protocol_whitelist', 'file', '-i', str(source)]
    if item['role'] == 'voice':
        start, end = item['interval']
        require(0 <= start < end, 'invalid audio interval')
        args += ['-ss', str(start), '-t', str(end-start), '-map', '0:a:0', '-c:a', 'pcm_s16le']
    else:
        frame = item.get('frame', 0)
        require(type(frame) is int and frame >= 0, 'invalid frame index')
        args += ['-map', '0:v:0', '-vf', f'select=eq(n\\,{frame})', '-frames:v', '1']
    subprocess.run(args + [str(dest)], check=True)
    require(dest.is_file() and dest.stat().st_size, f"missing media for {item['id']}")
    if item['role'] == 'voice':
        import wave
        with wave.open(str(dest)) as clip:
            require(abs(clip.getnframes()/clip.getframerate() - (end-start)) < 0.002, 'short audio')


def prepare(plan, sources, folder, dest):
    data, hashes = upstream(folder)
    catalog = targets(data) if data else {key: {} for key in plan['targets']}
    require(plan['items'] and catalog, 'empty asset plan')
    media = dest / 'media'
    media.mkdir()
    shots = {s['id'] for s in data.get('storyboard', {}).get('shots', [])}
    ids = set()
    provenance = {}
    style = data['project']['visual_style'] if visual.KEY in data else ''
    for item in plan['items']:
        key, target, role = item['id'], item['target'], item['role']
        require(re.fullmatch('[a-zA-Z0-9_-]+', key) and key.lower() not in ids, 'invalid or duplicate ID')
        ids.add(key.lower())
        require(target in catalog, f'{key}: unknown target {target}')
        require(role in ('image','voice','boundary','comparison'), 'unknown role')
        if data:
            require(set(item.get('shots', [])) <= shots, 'unknown shot')
            require((role == 'boundary') == target.startswith('shots/') or role == 'comparison', 'wrong boundary role')
            require(role != 'voice' or target.startswith('characters/'), 'wrong voice owner')
        for field in ('title','preserve','vary','usage'):
            require(isinstance(item[field], str) and item[field].strip(), f'{key}: missing {field}')
        require(not {'status','file','sha256','existing'}.intersection(item), 'derived fields in draft')
        if role == 'boundary' and catalog[target].get('image_uri'):
            item['existing'] = '上游已有边界地址，未联网核实。请先核对绑定，默认保留。'
        elif role == 'image' and catalog[target].get('reference_images'):
            item['existing'] = '上游已有参考地址，未联网核实。优先核实并复用。'
        if 'source' not in item:
            require(isinstance(item.get('prompt'), str) and item['prompt'].strip()
                    and role != 'comparison', f'{key}: missing asset brief')
            if role in ('image','boundary'):
                require('subject' in item, f'{key}: missing subject for new visual brief')
                _, item['prompt'], _ = asset_prompt.compile_prompt(
                    item, item['prompt'], style, linked=visual.KEY in data)
            item['status'] = 'missing'
            continue
        label = item['source']
        path = sources[label].resolve(strict=True)
        require(path.is_file() and 'keys' not in path.parts, 'invalid media source')
        if label not in provenance:
            provenance[label] = dict(name=path.name, sha256=digest(path))
        file = media / (key + ('.wav' if role == 'voice' else '.png'))
        extract(path, item, file)
        item.update(file='media/'+file.name, sha256=digest(file),
                    status='comparison' if role == 'comparison' else 'candidate')
    manifest = dict(version=1, title=plan['title'], status='pending_review', upstream=hashes,
                    sources=provenance, items=plan['items'], joins=plan.get('joins', []))
    if visual.KEY in data:
        manifest['visual_style'] = data['project']['visual_style']
    write(dest/'assets.json', manifest)
    (dest/'index.html').write_text(review(manifest), encoding='utf-8')
    return dict(status='pending_review', manifest_sha256=digest(dest/'assets.json'),
                candidates=sum(i['status']=='candidate' for i in plan['items']),
                missing=sum(i['status']=='missing' for i in plan['items']))


def register(selection, package, folder, dest):
    data, hashes = upstream(folder)
    require(data and digest(package/'assets.json') == selection['manifest_sha256'], 'stale selection')
    manifest = read(package/'assets.json')
    require(manifest['upstream'] == hashes, 'upstream changed')
    items = {i['id']: i for i in manifest['items']}
    selected = {}
    catalog = targets(data)
    require(selection.get('approved'), 'no images approved')
    replacements = selection.get('replace_unverified', {})
    require(not replacements or (not (folder/'delivery-check.json').exists()
            and replacements.keys() <= selection['approved'].keys()), 'locked or unapproved replacement')
    for key, url in selection['approved'].items():
        item = items[key]
        require(item['status']=='candidate' and item['role'] in ('image','boundary'), 'not an image candidate')
        if url == 'local':
            url = transport.PREFIX + item['sha256']
            selected[url] = item
        else:
            require(digest(package/item['file']) == item['sha256'], 'changed candidate')
            address = urlsplit(url)
            require(address.scheme in ('http','https') and address.hostname and not address.username, 'invalid image URL')
        target = catalog[item['target']]
        if item['role']=='boundary':
            if key in replacements:
                require(target.get('image_uri') and target['image_uri'] == replacements[key],
                        'stale boundary replacement')
            else:
                require(target.get('image_uri', url)==url, 'conflicting boundary')
            target['image_uri'] = url
        else:
            require(key not in replacements, 'only external placeholder boundaries can be replaced')
            if url not in target['reference_images']:
                target['reference_images'].append(url)
    if (folder / 'delivery-check.json').exists():
        locked, draft = dest.parent/'locked', dest.parent/'draft'
        locked.mkdir()
        draft.mkdir()
        for key, value in data.items():
            write((draft if key in ('direction','handoff') else locked)/(key+'.json'), value)
        dest.rmdir()  # Empty staging directory owned by this invocation.
        subprocess.run([sys.executable, '-B', str(Path(__file__).with_name('deliver.py')),
                        'direction', str(draft), str(dest), '--locked', str(locked)], check=True,
                       stdout=subprocess.DEVNULL)
    else:
        for key, value in data.items():
            write(dest/(key+'.json'), value)
    require(upstream(dest)[0] == data, 'snapshot differs from approved projection')
    for target in catalog.values():
        for ref in target.get('reference_images', []) + [target.get('image_uri', '')]:
            if transport.local(ref):
                image = (transport.candidate(package, selected[ref]) if ref in selected else
                         transport.verified(transport.path(folder, ref), ref[len(transport.PREFIX):]))
                transport.stage(dest, ref, image)
    write(dest/'asset-selection.json', selection)
    return dict(status='registered', images=len(selection['approved']))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('plan', type=Path)
    p.add_argument('output', type=Path)
    p.add_argument('--direction', type=Path)
    p.add_argument('--source', action='append', default=[], metavar='LABEL=PATH')
    p.add_argument('--register', type=Path, metavar='REVIEWED_PACKAGE')
    a = p.parse_args()
    try:
        require(not a.output.exists(), 'choose a new output folder')
        a.output.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=a.output.parent) as tmp:
            draft = Path(tmp)/'staged'
            draft.mkdir()
            plan = read(a.plan)
            if a.register:
                result = register(plan, a.register, a.direction, draft)
            else:
                sources = {k: Path(v) for k,v in (s.split('=',1) for s in a.source)}
                require(len(sources)==len(a.source), 'duplicate source label')
                result = prepare(plan, sources, a.direction, draft)
                write(draft/'asset-check.json', result)
            draft.rename(a.output)
            print(json.dumps(result))
    except (OSError, ValueError, KeyError, TypeError, AttributeError, subprocess.CalledProcessError) as error:
        p.exit(1, f'Blocked: {error}\n')


if __name__ == '__main__':
    main()
