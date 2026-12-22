"""List continuity candidates before generation and record the selected reference strategy."""
import argparse
import json
from pathlib import Path

if __package__:
    from .prepare_assets import targets, upstream
else:
    from prepare_assets import targets, upstream

CHOICES = ('existing', 'generated', 'mixed', 'text-only', 'preview')


def inventory(data):
    # Cast is declared per scene. These are possible appearances, not proof of visibility.
    scenes = {s['id']: s for s in data.get('story-timed', data['story'])['scenes']}
    candidates = {}
    for shot in data['storyboard']['shots']:
        scene = scenes[shot['scene_id']]
        keys = ['locations/' + scene['location_id']]
        keys.extend('characters/' + cid for cid in scene['character_ids'])
        keys.extend('props/' + pid for pid in shot['prop_ids'])
        for key in keys:
            candidates.setdefault(key, []).append(shot['id'])
    catalog = targets(data)
    return dict(candidates=candidates,
                recurring=[key for key, shots in candidates.items() if len(shots) > 1],
                registered=[key for key, item in catalog.items()
                            if item.get('reference_images') or item.get('image_uri')],
                boundaries=[key for key in catalog if key.startswith('shots/')])


def build(bundle, choice):
    if choice not in CHOICES:
        raise ValueError('review asset inventory and specify --assets before generation')
    jobs = bundle['generation']['jobs']
    bindings = {j['id']: j['image_role'] for j in jobs if j['reference_images']}
    if choice == 'text-only' and bindings:
        raise ValueError('text-only cannot include reference images')
    if choice in ('existing', 'generated', 'mixed') and not bindings:
        raise ValueError('asset strategy selected but no images bound to any job')
    assets = inventory(bundle)
    for job in jobs:
        role = job.get('image_role')
        if role in ('first_frame', 'first_last_frame'):
            endpoints = [f"shots/{job['shot_ids'][0]}/start"]
            if role == 'first_last_frame':
                endpoints.append(f"shots/{job['shot_ids'][-1]}/end")
            for key in endpoints:
                if key not in assets['registered']:
                    raise ValueError(f"{job['id']}: missing boundary image {key}")
    return dict(choice=choice, inventory=assets, bindings=bindings)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('direction', type=Path)
    try:
        data, _ = upstream(parser.parse_args().direction)
        print(json.dumps(inventory(data), ensure_ascii=False, indent=2))
    except (OSError, KeyError, ValueError, TypeError) as error:
        parser.error(str(error))
