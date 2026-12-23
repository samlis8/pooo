import hashlib
import shutil
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CASES = ROOT / 'tests/acceptance/cases'


def read(path):
    return json.loads(path.read_text())


def put(folder, name, value):
    (folder / (name + '.json')).write_text(json.dumps(value))


class DeliveryTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.raw = self.root / 'draft'
        self.raw.mkdir()
        self.out = self.root / 'published'

    def gate(self, *args, blocked=False):
        p = subprocess.run([sys.executable, '-B', ROOT / 'tools/deliver.py', args[0],
                            self.raw, self.out, *args[1:]], capture_output=True, text=True)
        self.assertEqual(p.returncode, int(blocked), p.stdout + p.stderr)
        report = json.loads(p.stdout)
        self.assertEqual(read(self.out / 'delivery-check.json'), report)
        if blocked:
            self.assertEqual(report['status'], 'blocked')
            self.assertEqual(len(list(self.out.iterdir())), 1)
        else:
            self.assertTrue(report['readback'])
        return report

    def test_story_format_preserves_input(self):
        novel = read(ROOT / 'examples/threshing-novel.json')
        for scene in novel['story']['scenes']:
            for beat in scene['beats']:
                beat['novel_ref']['chapter'] = 2
        for key in ['project', 'story']:
            put(self.raw, key, novel[key])
        result = self.gate('story')
        self.assertEqual(result['changed'], ['story'])
        self.assertEqual(read(self.raw / 'story.json'), novel['story'])
        self.assertEqual(read(self.out / 'story.json')['scenes'][0]['beats'][0]['novel_ref']['chapter'], '2')

    def prepare(self, folder):
        return subprocess.run([sys.executable, '-B', ROOT / 'tools/prepare_storyboard.py',
                               folder / 'story.json'], capture_output=True, text=True)

    def test_extracted_story_needs_style_for_creative_but_not_source_board(self):
        for key in ('project', 'story'):
            put(self.raw, key, read(CASES / '09' / (key + '.json')))
        story = read(self.raw / 'story.json')
        story['scenes'][0]['beats'][0]['source'] = dict(start_seconds=0, end_seconds=5, evidence='原片')
        put(self.raw, 'story', story)
        self.assertEqual(self.gate('story', '--extract-duration', '5')['status'], 'ready')
        extracted = self.out
        self.assertFalse((extracted / 'visual-style.json').exists())
        result = self.prepare(extracted)
        self.assertEqual(result.returncode, 1)
        self.assertFalse(result.stdout)
        self.assertIn('confirm visual style', result.stderr)

        self.raw = self.root / 'board'
        self.raw.mkdir()
        board = read(CASES / '09/storyboard.json')
        board.pop('mode')
        put(self.raw, 'storyboard', board)
        self.out = self.root / 'creative'
        result = self.gate('storyboard', '--locked', extracted, blocked=True)
        self.assertIn('confirm visual style', result['checks'][-1])

        board.update(mode='extract', source_video=dict(uri='original.mp4', fps_num=30,
                                                       fps_den=1, total_frames=150))
        board['shots'][0]['source_range'] = dict(start_frame=0, end_frame=150,
                                                transition_in='start', verification='confirmed')
        put(self.raw, 'storyboard', board)
        self.out = self.root / 'reconstruction'
        self.assertEqual(self.gate('storyboard', '--locked', extracted)['status'], 'ready')
        self.assertEqual(read(self.out / 'project.json'), read(extracted / 'project.json'))
        self.assertFalse((self.out / 'visual-style.json').exists())

        self.raw = extracted
        self.out = self.root / 'keep-original'
        self.gate('story', '--style', 'specified', '--extract-duration', '5')
        self.assertEqual(self.prepare(self.out).returncode, 0)
        self.assertEqual(read(self.out / 'story.json'), story)
        self.assertFalse((extracted / 'visual-style.json').exists())

    def test_rebuild_board_sidecars(self):
        src = CASES / '09'
        self.inputs = self.root / 'inputs'
        self.inputs.mkdir()
        for key in ('project', 'story'):
            put(self.inputs, key, read(src / (key + '.json')))
        put(self.raw, 'storyboard', read(src / 'storyboard.json'))
        (self.raw / 'scratch').mkdir()
        put(self.raw, 'scratch/plan', dict(shots={'s': dict(cut='亮稳', states={}, moves=[
            [2, '手指持续压着开关。'], [5, '指示灯由暗逐渐变绿。']])},
            lines={'b': [2.5]}, sync={'b': [['s', 1, 'during', '仍在变色']]}, custody=[]))
        result = self.gate('storyboard', '--locked', self.inputs, '--keep-total', blocked=True)
        self.assertIn('confirm visual style', result['checks'][-1])
        self.out = self.root / 'with-style'
        put(self.inputs, 'visual-style', dict(status='confirmed', source='specified',
                                             text=read(src / 'project.json')['visual_style']))
        result = self.gate('storyboard', '--locked', self.inputs, '--keep-total')
        self.assertEqual(result['changed'], ['editorial-timeline', 'story-timed'])

    def test_direction_block(self):
        bundle = read(ROOT / 'examples/lantern-flf.json')
        self.lock(bundle)
        put(self.raw, 'direction', bundle['direction'])
        notes = {s['id']: dict(entry='a', exit='b', join='c', visible='d', capture='e',
                               post='f', refs='g', blocks=[['assets','missing']])
                 for s in bundle['storyboard']['shots']}
        put(self.raw, 'handoff', dict(scenes={s['scene_id']: 'x' for s in bundle['storyboard']['shots']},
                                      shots=notes))
        self.assertIn('unresolved handoff', self.gate('direction', '--locked', self.inputs,
                                                     blocked=True)['checks'][-1])

    def lock(self, bundle):
        self.inputs = self.root / 'inputs'
        self.inputs.mkdir()
        for key in ('project', 'story', 'storyboard', 'direction'):
            put(self.inputs, key, bundle[key])

    def test_preview_and_stale_bundle_rebuilt_together(self):
        bundle = read(ROOT / 'examples/lantern-flf.json')
        self.lock(bundle)
        put(self.raw, 'generation', bundle['generation'])
        put(self.raw, 'output', {})
        result = self.gate('generation', '--locked', self.inputs, '--preview', '--flf', '--assets', 'existing')
        self.assertEqual(result['changed'], ['asset-plan', 'output', 'preview'])
        self.assertEqual(read(self.out / 'output.json'), bundle)
        self.assertEqual(len(read(self.out / 'preview.json')['requests']), 2*len(bundle['generation']['jobs']))

    @unittest.skipUnless(shutil.which('ffmpeg'), 'FFmpeg required')
    def test_local_delivery_checks_dimensions_and_stages_only_bound_png(self):
        for edge in [256, 320]:
            image = subprocess.check_output(['ffmpeg', '-v', 'error', '-f', 'lavfi', '-i',
                f'color=blue:s={edge}x{edge}', '-frames:v', '1', '-threads', '1',
                '-f', 'image2pipe', '-c:v', 'png', '-'])
            digest = hashlib.sha256(image).hexdigest()
            bundle = json.loads((ROOT / 'examples/lantern-flf.json').read_text().replace(
                'https://example.com/A.png', 'pooo-png:' + digest))
            self.root = self.raw.parent / str(edge)
            self.root.mkdir()
            self.out = self.root / 'published'
            self.lock(bundle)
            (self.inputs / 'references').mkdir()
            name = digest + '.png'
            (self.inputs / 'references' / name).write_bytes(image)
            (self.inputs / 'references' / 'unselected.png').write_bytes(image)
            put(self.raw, 'generation', bundle['generation'])
            result = self.gate('generation', '--locked', self.inputs, '--preview', '--model', 'seedance',
                               '--assets', 'existing', blocked=edge < 300)
            if edge < 300:
                self.assertIn("300", result['checks'][-1])
            else:
                self.assertEqual(list((self.out / 'references').iterdir()), [self.out / 'references' / name])
                self.assertEqual((self.out / 'references' / name).read_bytes(), image)

    def test_asset_choice_required_even_for_external_inputs(self):
        bundle = read(ROOT / 'examples/lantern-flf.json')
        self.lock(bundle)
        put(self.raw, 'generation', bundle['generation'])
        report = self.gate('generation', '--locked', self.inputs, blocked=True)
        self.assertIn('--assets', report['checks'][-1])

    def test_text_only_cannot_send_images(self):
        bundle = read(ROOT / 'examples/lantern-flf.json')
        self.lock(bundle)
        put(self.raw, 'generation', bundle['generation'])
        report = self.gate('generation', '--locked', self.inputs, '--assets', 'text-only', blocked=True)
        self.assertIn('text-only', report['checks'][-1])

    def test_asset_inventory_and_text_choice(self):
        bundle = read(ROOT / 'examples/threshing-novel.json')
        self.lock(bundle)
        put(self.raw, 'generation', bundle['generation'])
        inventory = json.loads(subprocess.check_output(
            [sys.executable, ROOT / 'tools/asset_plan.py', self.inputs]))
        self.assertIn('characters/girl', inventory['recurring'])
        self.assertIn('locations/threshing_ground', inventory['recurring'])
        self.assertIn('props/letter', inventory['candidates'])
        self.gate('generation', '--locked', self.inputs, '--assets', 'text-only')
        plan = read(self.out / 'asset-plan.json')
        self.assertEqual(plan['choice'], 'text-only')
        self.assertEqual(plan['inventory'], inventory)

    def test_image_choice_cannot_silently_fall_back_to_text(self):
        bundle = read(ROOT / 'examples/threshing-novel.json')
        self.lock(bundle)
        put(self.raw, 'generation', bundle['generation'])
        report = self.gate('generation', '--locked', self.inputs, '--assets', 'mixed', blocked=True)
        self.assertIn('no images', report['checks'][-1])

    def test_registered_portrait_cannot_replace_missing_endpoint(self):
        bundle = read(ROOT / 'examples/lantern-flf.json')
        uri = bundle['storyboard']['shots'][0]['keyframes'][0].pop('image_uri')
        bundle['project']['characters'][0]['reference_images'] = [uri]
        self.lock(bundle)
        put(self.raw, 'generation', bundle['generation'])
        report = self.gate('generation', '--locked', self.inputs, '--assets', 'existing', blocked=True)
        self.assertIn('shots/shot_1/start', report['checks'][-1])

    def test_no_job_for_missing_asset(self):
        result = self.gate('generation', '--locked', CASES / '08', '--flf', '--preview', blocked=True)
        self.assertEqual(len(result['checks']), 2)
        self.assertIn('end missing image_uri', result['checks'][-1])

    def test_locked_input_cannot_be_replaced(self):
        put(self.raw, 'story', {})
        result = self.gate('story', '--locked', CASES / '09', blocked=True)
        self.assertIn('changed locked story', result['checks'][-1])

    def test_no_second_repair_or_model_substitution(self):
        bundle = read(ROOT / 'examples/lantern-flf.json')
        self.lock(bundle)
        bundle['generation']['jobs'][0]['duration_seconds'] = 99
        put(self.raw, 'generation', bundle['generation'])
        result = self.gate('generation', '--locked', self.inputs, '--preview', blocked=True)
        self.assertEqual(len(result['checks']), 2)
        self.assertIn('duration mismatch', result['checks'][-1])

    def test_modified_ready_file_blocks_next_stage(self):
        src = CASES / '09'
        for key in ('project', 'story'):
            put(self.raw, key, read(src / (key + '.json')))
        self.assertEqual(self.gate('story')['checks'], ['passed'])
        locked = self.out
        project = read(locked / 'project.json')
        project['visual_style'] = 'different'
        put(locked, 'project', project)
        self.out = self.root / 'next'
        report = self.gate('storyboard', '--locked', locked, blocked=True)
        self.assertIn('modified upstream project', report['checks'][-1])

    def test_partial_lock_does_not_accept_draft_replacement(self):
        self.inputs = self.root / 'inputs'
        self.inputs.mkdir()
        put(self.inputs, 'project', read(CASES / '09/project.json'))
        put(self.raw, 'story', read(CASES / '09/story.json'))
        result = self.gate('storyboard', '--locked', self.inputs, blocked=True)
        self.assertIn('incomplete locked inputs', result['checks'][-1])

    def test_missing_lock(self):
        report = self.gate('direction', blocked=True)
        self.assertIn('missing --locked', report['checks'][-1])

    def test_pending_style_blocks_board_until_exact_approval(self):
        for key in ('project','story'):
            put(self.raw,key,read(CASES/'09'/(key+'.json')))
        result = self.gate('story','--style','recommend')
        self.assertEqual(result['status'],'pending_style')
        pending = self.out
        self.assertEqual(self.prepare(pending).returncode, 1)
        self.out = self.root/'blocked'
        result = self.gate('storyboard','--locked',pending,blocked=True)
        self.assertIn('upstream delivery blocked',result['checks'])
        self.raw = pending
        self.out = self.root/'confirmed'
        self.assertEqual(self.gate('story','--style','confirm')['status'],'ready')
        for key in ('project.json','story.json'):
            self.assertEqual(read(self.out/key),read(pending/key))
        self.assertEqual(read(self.out/'visual-style.json')['status'],'confirmed')
        self.assertEqual(self.prepare(self.out).returncode, 0)
        altered = read(self.out/'story.json')
        altered['title'] = 'changed'
        put(self.out, 'story', altered)
        self.assertEqual(self.prepare(self.out).returncode, 1)
        project = read(pending/'project.json')
        project['visual_style'] = 'changed'
        put(pending,'project',project)
        self.out = self.root/'stale'
        self.gate('story','--style','confirm',blocked=True)

    def test_user_style_carries_into_board(self):
        for key in ('project','story'):
            put(self.raw,key,read(CASES/'09'/(key+'.json')))
        project = read(self.raw/'project.json')
        project['visual_style'] = '剪纸叠层，纸边透光'
        put(self.raw,'project',project)
        self.assertEqual(self.gate('story','--style','specified')['status'],'ready')
        approved = self.out
        self.out = self.root/'board'
        put(self.raw,'storyboard',read(CASES/'09/storyboard.json'))
        (self.raw/'scratch').mkdir()
        put(self.raw,'scratch/plan',dict(shots={'s': dict(cut='亮稳',states={},moves=[
            [2,'手指持续压着开关。'],[5,'指示灯由暗逐渐变绿。']])},
            lines={'b':[2.5]},sync={'b':[['s',1,'during','仍在变色']]},custody=[]))
        self.gate('storyboard','--locked',approved,'--keep-total')
        self.assertEqual(read(self.out/'visual-style.json'),
                         dict(text=project['visual_style'],status='confirmed',source='specified'))
