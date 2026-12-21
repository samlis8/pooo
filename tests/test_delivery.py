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
        result = self.gate('generation', '--locked', self.inputs, '--preview', '--flf')
        self.assertEqual(result['changed'], ['output', 'preview'])
        self.assertEqual(read(self.out / 'output.json'), bundle)
        self.assertEqual(len(read(self.out / 'preview.json')['requests']), 2*len(bundle['generation']['jobs']))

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
