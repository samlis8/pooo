"""Compile a locked edit into self-contained native audiovisual prompts, offline."""
import re
from copy import deepcopy
from decimal import Decimal

MARK = '【原生音画】'


def require(ok, why):
    if not ok:
        raise ValueError(why)


def text(value):
    return isinstance(value, str) and bool(value.strip())


def time(value):
    return Decimal(str(value))


def compile_prompts(bundle, timeline, plan):
    """Inputs already passed validate_bundle and check_timeline. Never retime a line."""
    require(isinstance(plan, dict), 'native-plan.json required for native dialogue')
    require(isinstance(timeline, dict), 'native generation requires editorial-timeline.json')
    language, voices, views = plan['language'], plan['voices'], plan['visibility']
    require(text(language) and isinstance(voices, dict) and isinstance(views, dict), 'invalid language, voices or visibility')
    scenes = {s['id']: s for s in bundle['story']['scenes']}
    lines = {(b['id'], i): line for s in scenes.values() for b in s['beats']
             for i, line in enumerate(b['dialogue'])}
    speakers = {line['speaker_id'] for line in lines.values()}
    require(set(voices) == speakers, 'voice IDs must match all speaking characters')
    for key, voice in voices.items():
        require(text(voice['name']) and text(voice['timbre']), f'{key}: missing name or timbre')
    shots = {s['id']: s for s in bundle['storyboard']['shots']}
    rows = {s['shot_id']: s for s in timeline['shots']}
    sounds = {s['shot_id']: s['sound'] for s in bundle['direction']['shots']}
    require(set(views) == {k for k, r in rows.items() if r['dialogue_refs']},
            'visibility must cover exactly shots with dialogue, including carries')
    gen = deepcopy(bundle['generation'])
    require(set(plan['cast']) == {j['id'] for j in gen['jobs']}, 'cast must cover every job')
    assets = {k: {v['id']: v for v in bundle['project'][k]} for k in ('characters','locations','props')}
    required = plan.get('required_images', {})
    require(isinstance(required, dict) and required.keys() <= plan['cast'].keys(), 'unknown required image job')
    done, report = set(), []
    for job in gen['jobs']:
        key, ids = job['id'], job['shot_ids']
        origin, stop = time(rows[ids[0]]['start_seconds']), time(rows[ids[-1]]['end_seconds'])
        require(stop-origin == time(job['duration_seconds']), f'{key}: duration differs from edit')
        bound = required.get(key, [])
        require(isinstance(bound, list) and set(bound) <= set(job['reference_images']),
                f'{key}: required reference image not bound')
        cast = plan['cast'][key]
        scene_ids = {shots[i]['scene_id'] for i in ids}
        allowed = {cid for sid in scene_ids for cid in scenes[sid]['character_ids']}
        require(isinstance(cast, list) and set(cast) <= allowed and len(set(cast)) == len(cast),
                f'{key}: invalid visible cast')
        cues, sound_rows = {}, []
        for sid in ids:
            row = rows[sid]
            left, right = time(row['start_seconds']), time(row['end_seconds'])
            refs = row['dialogue_refs']
            visibility = views.get(sid, [])
            require(isinstance(visibility, list) and len(visibility) == len(refs), f'{sid}: missing speaking position')
            for ref, mode in zip(refs, visibility):
                pair = ref['beat_id'], ref['line_index']
                line = lines[pair]
                speaker = line['speaker_id']
                require(mode in ('on', 'off'), f'{sid}: use on or off')
                require(mode != 'on' or speaker in cast, f'{sid}: visible speaker {speaker} absent from cast')
                a, b = time(ref['start_seconds']), time(ref['end_seconds'])
                require(origin <= a < b <= stop, f'{key}: regroup jobs, split dialogue {pair}')
                require(b-a == time(line['duration_seconds']), f'{key}: changed speech duration')
                cue = cues.setdefault(pair, dict(beat_id=pair[0], line_index=pair[1], speaker_id=speaker,
                    text=line['text'], tone=line['tone'], start=float(a-origin), end=float(b-origin), parts=[]))
                start, end = max(a, left)-origin, min(b, right)-origin
                expected = time(cue['parts'][-1]['end'] if cue['parts'] else cue['start'])
                require(expected == start < end and b-origin == time(cue['end']), f'{sid}: gap or duplicate speech {pair}')
                cue['parts'].append(dict(shot=sid, start=float(start), end=float(end), mode=mode))
            sound_rows.append(dict(shot=sid, start=float(left-origin), end=float(right-origin), **sounds[sid]))
        base = job['prompt'].partition(MARK)[0].rstrip()
        require(text(base), f'{key}: missing visual prompt')
        require(not any(re.search(r'(?:^|[“「：:"\s])' + re.escape(line['text']) + r'(?=$|[”」"\s，。！？])', base)
                        or (line['text'][-1] in '。！？!?…' and line['text'] in base) for line in lines.values()),
                f'{key}: supply visual-only draft, remove dialogue from visual text')
        script = [MARK, f'按段内秒数同步生成现场声音和画面。对白语言为{language}，仅说标出的原句，每条一次，跨镜连续。画内说话者口型同步，画外声由指定角色发出，听者保持自然反应。']
        if not cues:
            script.append('此段只呈现以下现场声景和指定音乐。')
        for pair, cue in sorted(cues.items(), key=lambda x: x[1]['start']):
            require(pair not in done and cue['parts'][-1]['end'] == cue['end'], f'{key}: incomplete or repeated {pair}')
            done.add(pair)
            voice = voices[cue['speaker_id']]
            parts = ' → '.join(f"{r['start']:g}–{r['end']:g}秒{'画内' if r['mode']=='on' else '画外'}"
                               for r in cue['parts'])
            script.append(f"{parts}｜{voice['name']}（{voice['timbre']}，{cue['tone']}）：「{cue['text']}」")
        for r in sound_rows:
            fx = '、'.join(r['effects']) or '以环境声为主'
            script.append(f"{r['start']:g}–{r['end']:g}秒｜环境：{r['ambience']}。动效：{fx}。音乐：{r['music']}")
        compiled = base + '\n' + '\n'.join(script)
        require(not job['attempts'] or compiled == job['prompt'], f'{key}: cannot rewrite attempted job')
        job['prompt'] = compiled
        used = dict(characters=cast, locations=sorted({scenes[s]['location_id'] for s in scene_ids}),
                    props=sorted({prop for sid in ids for prop in shots[sid]['prop_ids']}))
        bindings = []
        for kind, keys in used.items():
            for asset_id in keys:
                item = assets[kind][asset_id]
                images = item['reference_images']
                bindings.append(dict(kind=kind, id=asset_id, description=item['description'], available=images,
                                     bound=[img for img in images if img in job['reference_images']]))
        report.append(dict(job_id=key, image_role=job.get('image_role'),
                           reference_images=job['reference_images'], start=float(origin), end=float(stop), dialogue=list(cues.values()),
                           sound=sound_rows, assets=bindings, entry=shots[ids[0]]['start_state'],
                           exit=shots[ids[-1]]['end_state']))
    require(done == set(lines), 'dialogue coverage mismatch')
    return gen, dict(language=language, voices=voices, line_count=len(done), jobs=report)
