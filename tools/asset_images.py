"""Offline image estimates and explicitly authorized, single-use image batches."""
import argparse
import hashlib
import re
import shutil
import subprocess
import uuid
from decimal import Decimal, InvalidOperation
from pathlib import Path

if __package__:
    from . import asset_provider as provider, asset_prompt
    from .prepare_assets import digest, read, write, require, review
    from .image_estimate import render
    from .pooo_config import preferred, credential, key_name
else:
    import asset_provider as provider, asset_prompt
    from prepare_assets import digest, read, write, require, review
    from image_estimate import render
    from pooo_config import preferred, credential, key_name

PROFILES = Path(__file__).with_name('image_profiles.json')
VISUAL = ('image', 'boundary')


def inventory(package):
    sha = digest(package/'assets.json')
    require(sha == read(package/'asset-check.json')['manifest_sha256'], 'changed manifest')
    manifest = read(package/'assets.json')
    index = {}
    for item in manifest['items']:
        key = item['id']
        require(re.fullmatch('[a-zA-Z0-9_-]+', key) and key not in index, 'invalid asset ID')
        index[key] = item
        if item['status']=='missing':
            require('file' not in item, 'unexpected file for missing asset')
        else:
            suffix = '.wav' if item['role']=='voice' else '.png'
            path = package / 'media' / (key+suffix)
            require(item['file'] == 'media/'+path.name and path.resolve().parent == package.resolve()/'media'
                    and not path.is_symlink() and digest(path) == item['sha256'], f'changed asset {key}')
    return sha, manifest, index


def reference_bytes(path):
    data = path.read_bytes()
    if len(data) <= provider.MAX_DATA_URI_BYTES:
        require(provider._image_mime_type(data)=='image/png', 'expected reviewed PNG')
        return data
    for edge, quality in ((1600, 3), (1200, 3), (900, 4), (640, 6), (480, 10)):
        data = subprocess.check_output([
            'ffmpeg','-nostdin','-v','error','-protocol_whitelist','pipe','-f','image2pipe',
            '-i','pipe:0','-frames:v','1','-vf',
            f"scale='min({edge},iw)':'min({edge},ih)':force_original_aspect_ratio=decrease",
            '-q:v',str(quality),'-c:v','mjpeg','-f','image2pipe','pipe:1'],input=path.read_bytes())
        if data and len(data) <= provider.MAX_DATA_URI_BYTES:
            return data
    raise ValueError('reference too large for inline upload')


def estimate(package, recipe, copies=None):
    sha, manifest, items = inventory(package)
    profiles = {m['id']:m for m in read(PROFILES)['profiles']}
    if 'profile' not in recipe and any('profile' not in spec for spec in recipe['images']):
        recipe = dict(recipe, profile=preferred('image'), use_saved_model=True)
    if recipe.get('use_saved_model'):
        require(recipe['profile']==preferred('image'), 'image model changed, request a new estimate')
    jobs, seen, total = [], set(), Decimal(0)
    currency = 'usd'
    for spec in recipe['images']:
        key = spec['id']
        item = items[key]
        require(key not in seen and item['role'] in VISUAL, f'{key}: duplicate or non-image')
        if item['status']=='candidate':
            seen.add(key)
            continue
        require(item['status']=='missing', f'{key}: unexpected status')
        model = spec.get('profile', recipe.get('profile'))
        require(model in profiles, 'select a supported image model')
        profile = profiles[model]
        unit = 'cny' if profile['protocol']=='dashscope' else 'usd'
        require(not jobs or currency==unit, 'use separate quotes for CNY and USD')
        currency = unit
        price = Decimal(profile['price_'+currency])
        require(price.is_finite() and price > 0, 'unpriced model')
        ratio = spec.get('ratio', recipe['ratio'])
        refs = spec.get('refs', [])
        require(isinstance(refs,list) and len(refs)==len(set(refs)), 'invalid reference list')
        pending = []
        for ref in refs:
            source = items[ref]
            require(source['role'] in VISUAL and (source['status']=='candidate' or ref in seen),
                    f'{key}: unplanned, circular or invalid reference {ref}')
            if source['status']=='missing':
                pending.append(ref)
        style = recipe.get('style','').strip()
        if 'visual_style' in manifest:
            require(not style or style == manifest['visual_style'], 'conflicting image recipe style')
            style = manifest['visual_style']
        kind, prompt, warnings = asset_prompt.compile_prompt(
            item, spec.get('prompt', item['prompt']), style, linked='visual_style' in manifest)
        body = provider.build_input(profile,prompt,ratio,['asset:'+ref for ref in refs])
        jobs.append(dict(id=key, title=item['title'], target=item['target'], usage=item['usage'],
                         kind=kind, warnings=warnings, prompt=prompt, ratio=ratio, profile=profile['id'], refs=refs,
                         pending=pending, input_preview=body, **{currency:str(price)}))
        seen.add(key)
        total += price
    inputs = {}
    for key in sorted({k for j in jobs for k in j['refs'] if k not in j['pending']}):
        data = reference_bytes(package/items[key]['file'])
        name = key + ('.png' if data.startswith(b'\x89PNG') else '.jpg')
        inputs[key] = dict(file='inputs/'+name, sha256=hashlib.sha256(data).hexdigest(), bytes=len(data))
        if copies is not None:
            copies[key] = data
    used = {job['profile']:profiles[job['profile']] for job in jobs}
    return dict(status='preview', title=manifest['title'], manifest_sha256=sha,
                recipe=recipe, inputs=inputs, profiles=used, jobs=jobs, **{'total_'+currency:str(total)},
                available={k:v['title'] for k,v in items.items()
                           if v['status']=='candidate' and v['role'] in VISUAL},
                excluded=[i['title'] for k,i in items.items() if i['status']=='missing' and k not in seen])


def preview(package, recipe, output):
    copies = {}
    q = estimate(package,recipe,copies)
    q["quote_id"] = uuid.uuid4().hex
    require(not output.exists(), 'new quote directory required')
    output.mkdir(parents=True)
    (output/'inputs').mkdir()
    for key,data in copies.items():
        (output/q['inputs'][key]['file']).write_bytes(data)
    write(output/'quote.json',q)
    (output/'index.html').write_text(render(q), encoding='utf-8')
    total = 'total_cny' if 'total_cny' in q else 'total_usd'
    return dict(status=q['status'], quote_sha256=digest(output/'quote.json'),
                images=len(q['jobs']), **{total:q[total]})


def save_image(data, path):
    # Decode exactly one provider image. No local file or network protocols in the decoder.
    subprocess.run(['ffmpeg','-nostdin','-v','error','-protocol_whitelist','pipe','-f','image2pipe',
                    '-i','pipe:0','-frames:v','1',str(path)], input=data, check=True)
    require(path.is_file() and path.stat().st_size, 'invalid provider image')


def execute(package, folder, decision):
    locked = folder/'quote.json'
    q = read(locked)
    require(digest(locked)==decision['quote_sha256'], 'approval does not match quote')
    require(q==dict(estimate(package,q['recipe']),quote_id=q['quote_id']), 'price, model, prompt or manifest changed')
    chosen = decision['jobs']
    require(isinstance(chosen,list) and chosen and len(chosen)==len(set(chosen)), 'invalid approval')
    jobs = [j for j in q['jobs'] if j['id'] in chosen]
    require(len(jobs)==len(chosen) and not any(j['pending'] for j in jobs),
            'unknown job or dependency needs a new reviewed asset package')
    currency = 'cny' if 'total_cny' in q else 'usd'
    require('max_'+currency in decision, 'approve budget in '+currency.upper())
    cost = sum(Decimal(j[currency]) for j in jobs)
    limit = Decimal(str(decision['max_'+currency]))
    require(limit.is_finite() and cost <= limit, 'over approved budget')
    refs = {key for job in jobs for key in job['refs']}
    require(isinstance(decision['approved_refs'],list) and set(decision['approved_refs'])==refs,
            'approve exactly the referenced images for upload')
    _, manifest, items = inventory(package)
    for key in chosen:
        require('subject' in items[key], f'{key}: missing subject, rebuild the asset plan and quote')
    for key in refs:
        ref = q['inputs'][key]
        require(digest(folder/ref['file'])==ref['sha256'], 'changed upload copy')
    for variable in {key_name('image', j['profile']) for j in jobs}:
        require(credential(variable), f'configure {variable} before submitting')
    run = folder/'run'
    run.mkdir()  # Exclusive claim before any network access, even if a response is lost.
    write(run/'approval.json',decision)
    results = run/'review'
    media = results/'media'
    media.mkdir(parents=True)
    for item in items.values():
        if 'file' in item:
            shutil.copyfile(package/item['file'],results/item['file'])
    for job in jobs:
        key = job['id']
        item = items[key]
        paths = [folder/q['inputs'][k]['file'] for k in job['refs']]
        receipt = run/(key+'.attempt.json')
        attempt = dict(status='submitting',id=key,profile=job['profile'],**{'estimate_'+currency:job[currency]})
        write(receipt,attempt)

        def submitted(prediction_id):
            attempt.update(status='submitted',prediction_id=prediction_id)
            write(receipt,attempt)

        try:
            data = provider.generate(q['profiles'][job['profile']],job['prompt'],job['ratio'],
                                     paths,on_submitted=submitted)
            path = media/(key+'.png')
            save_image(data,path)
            item.update(status='candidate',source=job['profile'],prompt=job['prompt'],
                        file='media/'+path.name,sha256=digest(path),refs=job['refs'],
                        prediction_id=attempt['prediction_id'])
            attempt.update(status='downloaded',sha256=item['sha256'])
            write(receipt,attempt)
        except Exception as exc:
            attempt.update(status='check_before_retry',error=type(exc).__name__)
            write(receipt,attempt)
            raise ValueError(f'{key}: inspect {receipt} and provider status before retry') from None
        # Keep completed candidates reviewable even when a later submission fails.
        write(results/'assets.json',manifest)
        write(results/'asset-check.json',dict(status='pending_review',manifest_sha256=digest(results/'assets.json'),
              candidates=sum(i['status']=='candidate' for i in items.values()),
              missing=sum(i['status']=='missing' for i in items.values())))
        (results/'index.html').write_text(review(manifest),encoding='utf-8')
    return dict(status='pending_review', images=len(jobs), **{'estimated_'+currency:str(cost)})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    actions = parser.add_subparsers(dest='command',required=True)
    for action in ('preview','execute'):
        cmd = actions.add_parser(action)
        cmd.add_argument('package',type=Path)
        cmd.add_argument('quote_dir',type=Path)
        cmd.add_argument('recipe' if action=='preview' else 'approval',type=Path)
    args = parser.parse_args()
    try:
        if args.command=='preview':
            print(preview(args.package,read(args.recipe),args.quote_dir))
        else:
            print(execute(args.package,args.quote_dir,read(args.approval)))
    except (subprocess.CalledProcessError, OSError, ValueError, KeyError, TypeError, InvalidOperation) as exc:
        parser.exit(1, f'Blocked: {exc}\n')


if __name__=='__main__':
    main()
