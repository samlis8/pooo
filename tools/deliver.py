"""Finalize one offline stage in a new directory. Drafts and approved inputs are read-only."""
import argparse
import copy
import hashlib
import json
import sys
import tempfile
from pathlib import Path

if not __package__:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tools import adapters, asset_plan, review_direction as director, review_story, review_storyboard, validate
from tools.prepare_storyboard import working_story
from tools.native_audio import compile_prompts
from tools import visual_style as visual
from tools import reference_transport as transport

STAGES = ('story', 'storyboard', 'direction', 'generation')
SECTIONS = ('project',) + STAGES
TIMED, LOG = 'story-timed', 'editorial-timeline'
ERRORS = (OSError, ValueError, TypeError, KeyError, IndexError, AttributeError, ArithmeticError)


def require(ok, message):
    if not ok:
        raise ValueError(message)


def write(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False) + '\n', encoding='utf8')


def digest(folder, key):
    return hashlib.sha256((folder / (key + '.json')).read_bytes()).hexdigest()


def load(folder, names):
    return {key: director.read(folder / (key + '.json')) for key in names
            if (folder / (key + '.json')).is_file()}


def normalize(data, locked):
    """Only lossless mappings. Never infer a movement, duration, actor or missing image."""
    if 'story' not in locked:
        for scene in data['story']['scenes']:
            for beat in scene['beats']:
                ref = beat.get('novel_ref', {})
                if type(ref.get('chapter')) is int:
                    ref['chapter'] = str(ref['chapter'])
    if 'storyboard' not in locked:
        for shot in data.get('storyboard', {}).get('shots', []):
            if 'keyframes' not in shot and all(k in shot for k in ('start_keyframe', 'end_keyframe')):
                frames = []
                for moment in ('start', 'end'):
                    frame = shot.pop(moment + '_keyframe')
                    frame.setdefault('moment', moment)
                    require(frame['moment'] == moment, 'conflicting keyframe moment')
                    frames.append(frame)
                shot['keyframes'] = frames
            for frame in shot.get('keyframes', []):
                if frame['moment'] in ('start', 'end'):
                    shot.setdefault(frame['moment'] + '_state', frame['description'])


def check(data, locked, args, plan, repair=False):
    schema = director.read(validate.SCHEMA)

    def derived(key, value):
        if repair and key not in locked:
            data[key] = value
        require(data.get(key) == value, f'{key}.json missing or stale')

    for key, value in locked.items():
        require(data[key] == value, f'changed locked {key}')
    if repair:
        normalize(data, locked)
    project, story = data['project'], data['story']
    review_story.review(project, story)
    if args.source:
        review_story.source_review(project, story, args.source.read_text(), None)
    if args.extract_duration is not None:
        review_story.check_full_extract(story, args.extract_duration)
    if args.stage == 'story':
        return

    board = data['storyboard']
    if visual.KEY in data or (args.stage == 'storyboard' and board.get('mode', 'creative') == 'creative'):
        visual.confirmed(data.get(visual.KEY), project)
    validate.validate_shape(board, schema['$defs']['storyboard'], schema)
    if board.get('mode', 'creative') == 'creative' and 'storyboard' not in locked:
        require(plan is not None, 'creative storyboard requires scratch/plan.json')
        timed, log = review_storyboard.review(project, story, board, plan)
        derived(TIMED, timed)
        derived(LOG, log)
    if TIMED in data:
        timed = data[TIMED]
        review_story.review(project, timed)
        require(working_story(timed, args.keep_total, args.lock_beat) ==
                working_story(story, args.keep_total, args.lock_beat), 'timing changed locked story')
        story = timed
    validate.validate_board_links(project, story, board)
    log = data.get(LOG)
    if LOG in data:
        require(isinstance(log, dict), 'invalid editorial timeline')
        director.check_timeline(story, board, log)
    director.shot_facts(story, board, log)
    if args.stage == 'storyboard':
        return

    direction = data['direction']
    if args.stage == 'direction' or 'handoff' in data or 'direction' not in locked:
        handoff = data['handoff']
        director.check_pair(story, board, direction, handoff)
        blocks = {k: v['blocks'] for k, v in handoff['shots'].items() if v['blocks']}
        require(not blocks, f'unresolved handoff {blocks}')
        issues, _ = director.inspect_pair((direction, handoff), log, require_onsets=False)
        require(not issues, f'inconsistent direction {issues}')
    if args.stage == 'direction':
        return

    if args.flf and 'generation' not in data and data.get('profile', {}).get('shot_mode') == 'single_shot':
        for shot in board['shots']:
            for frame in shot['keyframes']:
                if not frame.get('image_uri'):
                    raise ValueError(f"{shot['id']} {frame['moment']} missing image_uri")
    gen = data['generation']
    if visual.KEY in data:
        styled = copy.deepcopy(gen)
        for job in styled['jobs']:
            text = visual.prompt(project['visual_style'], job['prompt'])
            require(not job['attempts'] or job['prompt'] == text, 'cannot restyle attempted job')
            job['prompt'] = text
        derived('generation', styled)
        gen = styled
    if 'profile' in data:
        require(gen['profile'] == data['profile'], 'generation profile mismatch')
    bundle = {key: data[key] for key in SECTIONS}
    bundle['story'] = story
    validate.validate_bundle(bundle, require_image_roles=True)
    if args.flf:
        frames = {s['id']: {f['moment']: f.get('image_uri') for f in s['keyframes']} for s in board['shots']}
        for job in gen['jobs']:
            for sid, moment in ((job['shot_ids'][0], 'start'), (job['shot_ids'][-1], 'end')):
                require(frames[sid].get(moment), f'{sid} {moment} missing image_uri')
            require(job.get('image_role') == 'first_last_frame', f"{job['id']} requires FLF")
    native = 'native-plan' in data or any(b['dialogue'] for s in story['scenes'] for b in s['beats'])
    if native:
        compiled, track = compile_prompts(bundle, log, data.get('native-plan'))
        derived('generation', compiled)
        derived('native-track', track)
        bundle['generation'] = gen = compiled
        validate.validate_bundle(bundle, require_image_roles=True)
    derived('asset-plan', asset_plan.build(bundle, args.assets))
    derived('output', bundle)
    if native or args.preview or args.model or 'preview' in data:
        models = list(dict.fromkeys(args.model or adapters.DEFAULT_MODELS))
        require(models, 'no model selected for offline preview')
        requests = [adapters.adapt(job, model) for job in gen['jobs'] for model in models]
        if native:
            jobs = {job['id']: job for job in gen['jobs']}
            profiles = adapters.load_model_profiles()
            for request in requests:
                model = request['provider']
                if model == transport.REPLICATE:
                    texts = [request['body']['input']['prompt']]
                else:
                    content = profiles[model]["protocol"]["fields"]["content"]
                    texts = [part['text'] for part in request['body'][content] if part['type'] == 'text']
                require(texts == [adapters.provider_prompt(jobs[request['job_id']], model)],
                        'adapter changed native prompt')
        derived('preview', dict(requests=requests, errors=[]))


def deliver(args):
    report = dict(stage=args.stage, status='blocked', checks=[], changed=[])
    target = args.output
    if args.stage != 'generation':
        require(not (args.model or args.preview or args.flf or args.assets), 'model and asset flags require generation stage')
    require(not target.exists(), 'choose a new output directory')
    target.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=target.parent) as name:
        temp = Path(name)
        try:
            names = list(SECTIONS[:SECTIONS.index(args.stage)+1])
            if 'storyboard' in names:
                names.extend((TIMED, LOG))
            if 'direction' in names:
                names.append('handoff')
            if 'generation' in names:
                names.extend(('asset-plan', 'profile', 'output', 'preview', 'native-plan', 'native-track'))
            require(args.draft.is_dir(), 'missing draft directory')
            require(args.stage == 'story' or args.locked, 'missing --locked upstream directory')
            mode = getattr(args, 'style', None)
            require(not mode or args.stage == 'story', 'style decisions belong to story')
            if args.stage == 'story':
                require(mode == 'confirm' or not (args.draft/'visual-style.json').exists(),
                        'use --style confirm for pending story or a fresh draft')
            elif (args.locked/'visual-style.json').exists():
                names.append(visual.KEY)
            require(args.stage == 'story' or not (args.draft/'visual-style.json').exists()
                    or visual.KEY in names, 'unexpected draft style')
            if args.locked:
                require(args.locked.is_dir(), 'missing locked directory')
                receipt = args.locked / 'delivery-check.json'
                if receipt.exists():
                    prior = director.read(receipt)
                    require(prior['status'] == 'ready', 'upstream delivery blocked')
                    require(prior['stage'] == SECTIONS[SECTIONS.index(args.stage)-1],
                            'expected previous stage receipt')
                    require(set(prior['files']) == set(prior['sha256']) ==
                            {k for k in names if (args.locked / (k + '.json')).is_file()},
                            'upstream file set changed')
                    for key in prior['files']:
                        if key in names:
                            require(digest(args.locked, key) == prior['sha256'][key], f'modified upstream {key}')
            locked = load(args.locked, names) if args.locked else {}
            if args.locked:
                required = set(SECTIONS[:SECTIONS.index(args.stage)])
                require(required <= locked.keys(), f'incomplete locked inputs: {sorted(required - locked.keys())}')
            data = {**locked, **load(args.draft, names)}
            if mode:
                data[visual.KEY] = visual.decision(args.draft, data['project'], mode)
                names.append(visual.KEY)
            plan = load(args.draft, ['scratch/plan']).get('scratch/plan') if 'storyboard' in names else None
            original = copy.deepcopy(data)
            try:
                check(data, locked, args, plan)
                report['checks'].append('passed')
            except ERRORS as first:
                report['checks'].append(str(first))
                check(data, locked, args, plan, repair=True)
                report['checks'].append('repaired')
            report['changed'] = sorted(k for k in data if data[k] != original.get(k))
            for key, value in data.items():
                write(temp / (key + '.json'), value)
            saved = load(temp, names)
            require(saved == data, 'disk readback mismatch')
            check(saved, locked, args, plan)
            if args.stage == 'generation':
                refs = {ref for job in saved['generation']['jobs'] for ref in job['reference_images']}
                for ref in sorted(refs):
                    if transport.local(ref):
                        image = transport.verified(transport.path(args.locked, ref), ref[len(transport.PREFIX):])
                        transport.stage(temp, ref, image)
                for request in saved.get('preview', {}).get('requests', []):
                    transport.prepare(temp, request)
            report.update(status='pending_style' if mode == 'recommend' else 'ready', files=sorted(saved), readback=True,
                          sha256={k: digest(temp, k) for k in saved})
        except ERRORS as error:
            report['checks'].append(str(error))
            if (temp/'references').is_dir():
                for path in (temp/'references').glob('*.png'):
                    path.unlink()
                (temp/'references').rmdir()
            for path in temp.glob('*.json'):
                path.unlink()
        write(temp / 'delivery-check.json', report)
        temp.rename(target)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('stage', choices=STAGES)
    parser.add_argument('draft', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--locked', type=Path, help='approved upstream files only')
    parser.add_argument('--style', choices=('specified','recommend','confirm'), help='story visual decision')
    parser.add_argument('--source', type=Path, help='single novel excerpt')
    parser.add_argument('--extract-duration', type=float, help='verified full unretimed source only')
    parser.add_argument('--keep-total', action='store_true')
    parser.add_argument('--lock-beat', action='append', default=[])
    parser.add_argument('--assets', choices=asset_plan.CHOICES, help='confirmed reference strategy for generation')
    parser.add_argument('--flf', action='store_true')
    parser.add_argument('--preview', action='store_true')
    parser.add_argument('--model', choices=adapters.MODEL_IDS, action='append')
    args = parser.parse_args()
    try:
        report = deliver(args)
    except ERRORS as exc:
        report = dict(status='blocked', checks=[str(exc)])
    print(json.dumps(report, ensure_ascii=False))
    return int(report['status'] == 'blocked')


if __name__ == '__main__':
    sys.exit(main())
