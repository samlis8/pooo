import copy
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from tools.prepare_storyboard import working_story
from tools.review_storyboard import review
from tools.storyboard_preview import render
from tools.validate import validate_bundle

ROOT = Path(__file__).resolve().parents[1]


class BoardReviewTests(unittest.TestCase):
    def setUp(self):
        self.bundle = json.loads((ROOT / 'examples/lantern.json').read_text())
        self.project, self.story, self.board = (self.bundle[k] for k in ('project', 'story', 'storyboard'))
        self.shot = self.board['shots'][0]
        self.a, self.b = self.story['scenes'][0]['beats']
        self.plan = {'shots': {'shot_1': {'cut': 'hold', 'parts': [4, 3]}}, 'lines': {}}

    def run_review(self):
        return review(self.project, self.story, self.board, self.plan)

    def test_silent_rebalance_within_fixed_total_and_bundle(self):
        self.plan['shots']['shot_1']['parts'] = [2.75, 4.25]
        original = copy.deepcopy(self.story)
        timed, log = self.run_review()
        self.assertEqual(self.story, original)
        self.assertEqual(log['shots'][0]['dialogue_refs'], [])
        self.assertEqual([row['proposed'] for row in log['beats']], [2.75, 4.25])
        validate_bundle(dict(self.bundle, story=timed))

    def split(self):
        self.shot.update(duration_seconds=1.1, beat_ids=[self.a['id']])
        self.board['shots'].append(dict(self.shot, id='next', duration_seconds=4,
                                        beat_ids=[self.a['id'], self.b['id']]))
        self.plan['shots'] = {'shot_1': {'cut': 'enter'}, 'next': {'cut': 'hold', 'parts': [1, 3]}}

    def test_bridge_and_half_open_cut(self):
        self.split()
        self.a['dialogue'] = [dict(speaker_id='mei', text='等我', tone='急', duration_seconds=1)]
        self.plan['lines'][self.a['id']] = [0.6]
        timed, log = self.run_review()
        self.assertEqual(timed['target_duration_seconds'], 5.1)
        first, second = [row['dialogue_refs'] for row in log['shots']]
        self.assertEqual(first, second)
        self.assertEqual(first[0]['end_seconds'], 1.6)
        self.plan['lines'][self.a['id']] = [0.1]
        self.assertFalse(self.run_review()[1]['shots'][1]['dialogue_refs'])
        self.plan['lines'][self.a['id']] = [1.1]
        self.assertFalse(self.run_review()[1]['shots'][0]['dialogue_refs'])

    def test_overlap_missing_and_overrun(self):
        self.split()
        self.a['dialogue'] = [dict(speaker_id='mei', text='等我', tone='急', duration_seconds=1)] * 2
        for offsets in ([0], [0, 0.9], [0.1, 1.2], [-1, 0], [False, 1], [0, float('nan')]):
            self.plan['lines'][self.a['id']] = offsets
            with self.subTest(offsets=offsets), self.assertRaises(ValueError):
                self.run_review()

    def test_prop_tracking_and_explained_ellipsis(self):
        self.split()
        self.project['props'].append(dict(id='letter', description='信', reference_images=[]))
        self.a['prop_ids'] = ['letter']
        for shot in self.board['shots']:
            shot['prop_ids'] = ['letter']
        with self.assertRaisesRegex(ValueError, 'missing prop'):
            self.run_review()
        first, second = self.plan['shots'].values()
        first['states'] = {'letter': ['table', 'pocket']}
        second['states'] = {'letter': ['hand', 'open']}
        with self.assertRaisesRegex(ValueError, 'unexplained'):
            self.run_review()
        second['reset'] = {'letter': 'cut past removal from pocket'}
        self.run_review()
        self.a['prop_ids'] = []
        with self.assertRaisesRegex(ValueError, 'prop outside'):
            self.run_review()

    def test_bad_allocations_and_source_mode(self):
        for parts in ([7], [0, 7], [3, 5], [4, -3]):
            self.plan['shots']['shot_1']['parts'] = parts
            with self.subTest(parts=parts), self.assertRaises(ValueError):
                self.run_review()
        self.board['mode'] = 'extract'
        with self.assertRaisesRegex(ValueError, 'retime'):
            self.run_review()

    def test_cli_no_overwrite(self):
        with tempfile.TemporaryDirectory() as tmp:
            paths = [Path(tmp)/k for k in ['p', 's', 'b', 'plan', 'out']]
            for path, obj in zip(paths, (self.project, self.story, self.board, self.plan)):
                path.write_text(json.dumps(obj))
            cmd = [sys.executable, ROOT/'tools/review_storyboard.py', *paths]
            subprocess.run(cmd, check=True, capture_output=True)
            target = paths[-1]/'story-timed.json'
            self.assertEqual(json.loads(target.read_text()), self.story)
            self.assertNotEqual(subprocess.run(cmd, capture_output=True).returncode, 0)
            self.assertEqual(json.loads(paths[1].read_text()), self.story)

    def test_working_copy_preserves_lines_and_explicit_locks(self):
        self.a['dialogue'] = [dict(speaker_id='mei', text='等我', tone='急', duration_seconds=1)]
        copy_text = working_story(self.story)
        self.assertNotIn('target_duration_seconds', copy_text)
        beat = copy_text['scenes'][0]['beats'][0]
        self.assertNotIn('duration_seconds', beat)
        self.assertEqual(beat['dialogue'], self.a['dialogue'])
        locked = working_story(self.story, keep_total=True, locked_beats=[self.a['id']])
        self.assertEqual(locked['target_duration_seconds'], 7)
        self.assertEqual(locked['scenes'][0]['beats'][0]['duration_seconds'], 4)
        self.assertNotIn('duration_seconds', locked['scenes'][0]['beats'][1])
        self.assertEqual(self.b['duration_seconds'], 3)
        with self.assertRaises(ValueError):
            working_story(self.story, locked_beats=['unknown'])

    def test_preview_uses_checked_cues_and_escapes_input(self):
        self.split()
        self.a['dialogue'] = [dict(speaker_id='mei', text='<script>x</script>', tone='急', duration_seconds=1)]
        self.plan['lines'][self.a['id']] = [0.6]
        timed, log = self.run_review()
        html = render(timed, self.board, log)
        self.assertNotIn('<script>', html)
        self.assertEqual(html.count('&lt;script&gt;'), 2)
        self.assertEqual(html.count('承接上镜'), 1)
        self.assertIn('1.1–5.1', html)
