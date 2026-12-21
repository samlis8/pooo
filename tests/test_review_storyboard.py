import copy
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from tools.prepare_storyboard import working_story
from tools.review_storyboard import check_readback, check_reading, check_repairs, review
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
            self.assertIn('草稿', (paths[-1]/'storyboard.html').read_text())
            self.assertEqual(json.loads((paths[-1]/'review-status.json').read_text())['status'], 'draft')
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

    def readback(self, audit):
        _, timeline = self.run_review()
        check_readback(self.story, self.board, self.plan, timeline, audit)

    def test_unchanged_labels_hide_an_impossible_action(self):
        self.shot['action'] = '梅从桌上拿起票，举在手里。'
        self.plan['shots']['shot_1']['states'] = {'ticket': ['held', 'held']}
        event = ['table', '从桌上拿起票', 'held']
        audit = {'shot_1': dict(events={'ticket': [event]}, voices=[], issues=[])}
        self.shot['start_state'] = '票在手上'
        stale = {'shot_1': dict(events={'ticket': [['held', '票在手上', 'held', '手指没有移动']]}, voices=[], issues=[])}
        with self.assertRaisesRegex(ValueError, 'reconstruct prerequisites'):
            self.readback(stale)
        self.run_review()  # Label equality alone misses the contradiction.
        with self.assertRaisesRegex(ValueError, 'requires table, found held'):
            self.readback(audit)
        self.shot['action'] = '梅把票放上桌，随后从桌上拿起票，举在手里。'
        steps = audit['shot_1']['events']['ticket']
        steps.insert(0, ['held', '把票放上桌', 'table'])
        self.readback(audit)
        steps[0][-1] = 'drawer'
        with self.assertRaisesRegex(ValueError, 'found drawer'):
            self.readback(audit)
        steps[0][-1] = 'table'
        event[-1] = 'pocket'
        with self.assertRaisesRegex(ValueError, 'ends at pocket'):
            self.readback(audit)
        event[-1] = 'held'
        self.shot['action'] = '梅一直握着票。'
        with self.assertRaisesRegex(ValueError, 'missing shot evidence'):
            self.readback(audit)

    def test_voices_follow_actual_intersections_and_speaker(self):
        self.split()
        self.a['dialogue'] = [dict(speaker_id='mei', text='等我', tone='急', duration_seconds=1)]
        self.plan['lines'][self.a['id']] = [0.1]
        self.shot['action'] = '梅隔着车窗喊话'
        self.board['shots'][1]['action'] = '车开动了'
        cue = [self.a['id'], 0, 'mei', 'start', '车开动了']
        audit = {'shot_1': dict(events={}, voices=[], issues=[]),
                 'next': dict(events={}, voices=[cue], issues=[])}
        with self.assertRaisesRegex(ValueError, 'shot_1: performed'):
            self.readback(audit)
        self.plan['lines'][self.a['id']] = [1.1]
        self.plan['shots']['shot_1']['states'] = {'mei': ['window', 'window']}
        audit['shot_1']['events']['mei'] = [['window', '隔着车窗', 'window', '她只喊话，没有走动']]
        self.readback(audit)  # Starts precisely on the cut.
        self.plan['lines'][self.a['id']] = [0.6]
        audit['shot_1']['voices'] = [[*cue[:4], '喊话']]
        with self.assertRaisesRegex(ValueError, 'next: performed'):
            self.readback(audit)
        cue[3] = 'carry'
        self.readback(audit)
        cue[2] = 'driver'
        with self.assertRaisesRegex(ValueError, 'driver'):
            self.readback(audit)
        cue[2] = 'mei'
        cue[4] = '喊话'
        with self.assertRaisesRegex(ValueError, 'missing shot evidence'):
            self.readback(audit)

    def test_readback_coverage_and_explicit_omission(self):
        self.split()
        audit = {k: dict(events={}, voices=[], issues=[]) for k in self.plan['shots']}
        with self.assertRaisesRegex(ValueError, 'silent shot needs'):
            self.readback(audit)
        with self.assertRaisesRegex(ValueError, 'cover exactly'):
            self.readback({})
        for key, state in [('shot_1', 'home'), ('next', 'station')]:
            self.plan['shots'][key]['states'] = {'mei': [state, state]}
            audit[key]['events']['mei'] = [[state, '梅', state]]
        self.plan['shots']['next']['reset'] = {'mei': '翌日，旅途省略'}
        with self.assertRaisesRegex(ValueError, 'already true'):
            self.readback(audit)
        for item in audit.values():
            item['events']['mei'][0].append('走动未离开所在场所')
        self.readback(audit)
        audit['next']['events'].clear()
        with self.assertRaisesRegex(ValueError, 'tracked states'):
            self.readback(audit)

    def test_cli_unresolved_conflict_creates_no_output(self):
        self.plan['shots']['shot_1']['states'] = {'mei': ['entrance', 'lamp']}
        with tempfile.TemporaryDirectory() as tmp:
            paths = [Path(tmp)/k for k in ['p', 's', 'b', 'plan', 'out']]
            for path, obj in zip(paths, (self.project, self.story, self.board, self.plan)):
                path.write_text(json.dumps(obj))
            audit = Path(tmp)/'audit.json'
            cmd = [sys.executable, ROOT/'tools/review_storyboard.py', *paths, '--audit', audit]
            for issues in [['动作与落幅冲突'], []]:
                audit.write_text(json.dumps({'shot_1': dict(events={'mei': [['entrance', '抬头看灯', 'lamp']]}, voices=[], issues=issues)}))
                result = subprocess.run(cmd, capture_output=True, text=True)
                self.assertEqual(result.returncode, int(bool(issues)))
                self.assertEqual(paths[-1].exists(), not issues)
                if issues:
                    self.assertIn(issues[0], result.stderr)
            self.assertEqual(json.loads((paths[-1]/'review-status.json').read_text())['status'],
                             'readback_checked')

    def test_repair_must_reconcile_boundary_fields(self):
        self.split()
        self.plan['shots']['shot_1']['states'] = {'letter': ['hand', 'hand']}
        self.plan['shots']['next']['states'] = {'letter': ['hand', 'desk']}
        before = copy.deepcopy(self.plan)
        self.plan['shots']['shot_1']['states']['letter'][1] = 'tray'
        self.plan['shots']['next']['states']['letter'][0] = 'tray'
        original = copy.deepcopy(self.board)
        audit = {'shot_1': {}, 'next': {}}
        args = original, before, self.board, self.plan, audit
        with self.assertRaises(ValueError) as error:
            check_repairs(*args)
        for field in ('end_frame', 'end_state', 'start_frame', 'start_state'):
            self.assertIn(field, str(error.exception))
        self.shot['end_state'] = '信落入托盘'
        self.board['shots'][1]['start_state'] = '信在托盘中'
        self.shot['keyframes'][1]['description'] = '托盘内平放一封信'
        with self.assertRaisesRegex(ValueError, 'unchanged start_frame'):
            check_repairs(*args)
        audit['next']['retained'] = {'start_frame': '画面只见梅的脸，托盘位于画外'}
        check_repairs(*args)

    def rehearsal(self):
        self.shot['action'] = '梅按铃。门开。'
        self.plan['shots']['shot_1']['moves'] = [[1.25, '梅按铃。'], [7, '门开。']]
        self.a['dialogue'] = [dict(speaker_id='mei', text='来了', tone='轻', duration_seconds=1)]
        self.plan['lines'][self.a['id']] = [1.25]
        cue = ['shot_1', 0, 'after', '按完铃才应答']
        self.plan['sync'] = {self.a['id']: [cue]}
        return cue

    def test_onset_depends_on_completed_action_in_same_shot(self):
        cue = self.rehearsal()
        self.plan['lines'][self.a['id']] = [1.24]
        with self.assertRaisesRegex(ValueError, 'onset 1.24'):
            self.run_review()
        self.plan['lines'][self.a['id']] = [1.25]
        timed, log = self.run_review()
        self.assertEqual(log['shots'][0]['moves'][1]['start_seconds'], 1.25)
        self.assertIn('按完铃才应答', render(timed, self.board, log))
        cue[2] = 'during'
        with self.assertRaisesRegex(ValueError, 'during'):
            self.run_review()
        cue[1] = 1
        self.run_review()
        cue[2] = 'lead'
        with self.assertRaisesRegex(ValueError, 'lead'):
            self.run_review()
        self.plan['lines'][self.a['id']] = [0]
        self.run_review()

    def test_moves_cover_action_and_time(self):
        self.rehearsal()
        for moves in [[], [[7, '门开。']], [[1, '梅按铃。'], [1, '门开。']],
                      [[6.9, self.shot['action']]], [[7.1, self.shot['action']]]]:
            self.plan['shots']['shot_1']['moves'] = moves
            with self.subTest(moves=moves), self.assertRaises(ValueError):
                self.run_review()

    def test_cross_cut_lead_and_invalid_sync(self):
        cue = self.rehearsal()
        self.split()
        for shot in self.board['shots']:
            self.plan['shots'][shot['id']]['moves'] = [[shot['duration_seconds'], shot['action']]]
        self.plan['lines'][self.a['id']] = [0.6]
        cue[:] = ['next', 0, 'lead', '<先听声>']
        timed, log = self.run_review()
        self.assertEqual(log['shots'][0]['dialogue_refs'], log['shots'][1]['dialogue_refs'])
        self.assertEqual(log['shots'][1]['moves'][0]['start_seconds'], 1.1)
        self.assertNotIn('<先听声>', render(timed, self.board, log))
        for bad in [[], [['next', True, 'lead', 'x']], [['next', 0, 'lead', '']],
                    [['next', 1, 'lead', 'x']], [['next', 0, 'during', 'x']]]:
            self.plan['sync'][self.a['id']] = bad
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                self.run_review()

    def test_working_rehearsal_never_needs_unlocked_estimates(self):
        self.rehearsal()
        self.plan['shots']['shot_1'].update(parts=[3, 5], moves=[[1.25, '梅按铃。'], [8, '门开。']])
        self.shot['duration_seconds'] = 8
        stripped = working_story(self.story)
        timed, timeline = review(self.project, stripped, self.board, self.plan, working=True)
        self.assertIsNone(timeline['beats'][0]['original'])
        self.assertEqual(working_story(timed), stripped)
        self.assertEqual(self.run_review()[0], timed)
        for locked in [working_story(self.story, keep_total=True),
                       working_story(self.story, locked_beats=[self.a['id']])]:
            with self.assertRaisesRegex(ValueError, 'locked'):
                review(self.project, locked, self.board, self.plan, working=True)
        del self.plan['sync']
        with self.assertRaisesRegex(ValueError, 'sync'):
            review(self.project, stripped, self.board, self.plan, working=True)

    def test_silent_rehearsal_and_legacy_compatibility(self):
        stripped = working_story(self.story)
        self.run_review()
        with self.assertRaisesRegex(ValueError, 'sync'):
            review(self.project, stripped, self.board, self.plan, working=True)
        self.plan['sync'] = {}
        self.plan['shots']['shot_1']['moves'] = [[7, self.shot['action']]]
        timed, timeline = review(self.project, stripped, self.board, self.plan, working=True)
        self.assertEqual(timed, self.story)
        self.assertFalse(timeline['shots'][0]['dialogue_refs'])

    def edit_case(self):
        self.rehearsal()
        self.shot['action'] = '梅放下杯子。后来又拿起杯子。'
        self.plan['shots']['shot_1']['moves'] = [[1.25, '梅放下杯子。'], [7, '后来又拿起杯子。']]
        self.plan['custody'] = [
            ['cup', 'shot_1', 0, 'release', '@mei', '#desk', '放下杯子'],
            ['cup', 'shot_1', 1, 'take', '#desk', '@mei', '拿起杯子']]
        return {'ends': {self.a['id']: ['放下杯子']},
                'transfers': [['cup', 'release', '@mei', '#desk', '放下杯子'],
                              ['cup', 'take', '#desk', '@mei', '拿起杯子']],
                'trim': {self.shot['scene_id']: ['shot_1', 5, '缩短等待']}}

    def test_reading_rejects_during_when_result_needed(self):
        reading = self.edit_case()
        timed, log = self.run_review()
        check_reading(reading, self.board, self.plan, log)
        self.assertIn('@mei', render(timed, self.board, log))
        self.plan['lines'][self.a['id']] = [0.4]
        self.plan['sync'][self.a['id']][0][2] = 'during'
        _, log = self.run_review()
        with self.assertRaisesRegex(ValueError, 'after completed'):
            check_reading(reading, self.board, self.plan, log)
        reading['ends'][self.a['id']] = [None]
        check_reading(reading, self.board, self.plan, log)

    def test_earlier_unrelated_move_does_not_authorize_speech(self):
        reading = self.edit_case()
        reading['ends'][self.a['id']] = ['拿起杯子']
        with self.assertRaisesRegex(ValueError, 'after completed'):
            check_reading(reading, self.board, self.plan, self.run_review()[1])

    def test_support_changes_even_when_condition_is_unchanged(self):
        reading = self.edit_case()
        take = self.plan['custody'][1]
        for start in ['@mei', '#floor']:
            take[4] = start
            with self.subTest(start=start), self.assertRaises(ValueError):
                self.run_review()
        take[4] = '#desk'
        self.plan['custody'].pop(0)
        with self.assertRaisesRegex(ValueError, 'missing release'):
            check_reading(reading, self.board, self.plan, self.run_review()[1])

    def test_same_copy_cannot_change_hands_twice_in_one_move(self):
        self.edit_case()
        self.plan['custody'].append(['cup', 'shot_1', 1, 'pass', '@mei', '@other', '拿起杯子'])
        with self.assertRaisesRegex(ValueError, 'cannot pass'):
            self.run_review()
        self.plan['custody'][-1][0] = 'another'
        self.run_review()

    def test_blind_trim_must_challenge_actual_draft(self):
        reading = self.edit_case()
        for trial in [0, 7, 8]:
            reading['trim'][self.shot['scene_id']][1] = trial
            with self.subTest(trial=trial), self.assertRaisesRegex(ValueError, 'shorter'):
                check_reading(reading, self.board, self.plan, self.run_review()[1])
        reading['trim'] = {}
        with self.assertRaisesRegex(ValueError, 'per scene'):
            check_reading(reading, self.board, self.plan, self.run_review()[1])

    def test_first_source_and_copy_match_independent_reading(self):
        reading = self.edit_case()
        self.plan['custody'][0][4] = '@another'
        with self.assertRaisesRegex(ValueError, 'from @mei'):
            check_reading(reading, self.board, self.plan, self.run_review()[1])
        self.plan['custody'][0][4] = '@mei'
        self.plan['custody'][1][0] = 'other-cup'
        with self.assertRaisesRegex(ValueError, 'missing take'):
            check_reading(reading, self.board, self.plan, self.run_review()[1])

    def test_cli_reading_requires_evidence_and_distinguishes_legacy(self):
        reading = self.edit_case()
        audit = {'shot_1': dict(events={}, issues=[], voices=[
            [self.a['id'], 0, 'mei', 'start', '后来又拿起杯子']])}
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            args = [root/name for name in ('p', 's', 'b', 'plan', 'out')]
            for path, obj in zip(args, (self.project, self.story, self.board, self.plan)):
                path.write_text(json.dumps(obj))
            (root/'audit').write_text(json.dumps(audit))
            cmd = [sys.executable, ROOT/'tools/review_storyboard.py', *args,
                   '--audit', root/'audit', '--before', *args[2:4], '--reading', root/'reading']
            for source in ['@other', '@mei']:
                reading['transfers'][0][2] = source
                (root/'reading').write_text(json.dumps(reading))
                result = subprocess.run(cmd, capture_output=True, text=True)
                self.assertEqual(result.returncode, int(source != '@mei'), result.stderr)
                self.assertEqual(args[-1].exists(), source == '@mei')
            status = json.loads((args[-1]/'review-status.json').read_text())
            self.assertEqual(status['status'], 'reading_checked')
            timeline = json.loads((args[-1]/'editorial-timeline.json').read_text())
            self.assertNotIn('responses', timeline)
            reading.update(responses=[[self.a['id'], 0, '拿起杯子', None]], splits=[])
            (root/'reading').write_text(json.dumps(reading))
            cmd[cmd.index(args[-1])] = root/'paced'
            subprocess.run(cmd, capture_output=True, check=True)
            timeline = json.loads((root/'paced/editorial-timeline.json').read_text())
            self.assertEqual(timeline['responses'][0]['gap_seconds'], -1)
            self.assertEqual([b['draft'] for b in timeline['beats']], [4, 3])

    def test_blind_preflight_needs_no_plan_or_original(self):
        reading = self.edit_case()
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            paths = [root/p for p in ['working-story.json', 'board.json', 'reading.json']]
            paths[0].write_text(json.dumps(working_story(self.story)))
            paths[1].write_text(json.dumps(self.board))
            for location, code in [('#floor', 1), ('@mei', 1), ('#desk', 0)]:
                reading['transfers'][1][2] = location
                paths[2].write_text(json.dumps(reading))
                result = subprocess.run([sys.executable, ROOT/'tools/check_reading.py', *paths],
                                        capture_output=True, text=True)
                self.assertEqual(result.returncode, code, result.stderr)
                self.assertNotIn('Traceback', result.stderr)

    def test_proposed_transfer_label_cannot_replace_action_evidence(self):
        reading = self.edit_case()
        draft = copy.deepcopy(self.board)
        draft['shots'][0]['action'] = '梅在桌边等候。'
        log = self.run_review()[1]
        for proposal in ('补充：放下杯子', 'Add action: 放下杯子'):
            reading['transfers'][0][-1] = proposal
            check_reading(reading, draft, self.plan, log)
        for proposal in ('禁止：放下杯子', '补充：拿起杯子', '补充：放下杯子后转身', '空白：'):
            reading['transfers'][0][-1] = proposal
            with self.assertRaisesRegex(ValueError, 'missing release'):
                check_reading(reading, draft, self.plan, log)
        reading['transfers'][0][-1] = '补充：放下杯子'
        with self.assertRaisesRegex(ValueError, 'missing release'):
            check_reading(reading, self.board, self.plan, log)
        reading['transfers'][0][-1] = '动作：放下杯子'
        draft['shots'][0]['action'] = '动作：放下杯子'
        with self.assertRaisesRegex(ValueError, 'missing release'):
            check_reading(reading, draft, self.plan, log)

class PaceTests(unittest.TestCase):
    def setUp(self):
        case = BoardReviewTests()
        case.setUp()
        self.reading = case.edit_case()
        self.reading.update(responses=[[case.a['id'], 0, '拿起杯子', None]], splits=[])
        self.board, self.plan = case.board, case.plan
        self.log = case.run_review()[1]

    def check(self):
        check_reading(self.reading, self.board, self.plan, self.log)

    def test_response_may_overlap_or_meet_end_but_not_leave_dead_air(self):
        move = self.log['shots'][0]['moves'][1]
        for start in (1.6, 2.25):
            move['start_seconds'] = start
            self.check()
        for start in (1.24, 2.251):
            move['start_seconds'] = start
            with self.assertRaisesRegex(ValueError, 'response'):
                self.check()

    def test_delay_needs_visible_evidence_in_gap(self):
        moves = self.log['shots'][0]['moves']
        moves[1]['start_seconds'] = 3
        self.reading['responses'][0][-1] = '退缩'
        with self.assertRaisesRegex(ValueError, 'unique'):
            self.check()
        moves.insert(1, dict(start_seconds=1.25, end_seconds=2.7, action='她退缩了。'))
        with self.assertRaisesRegex(ValueError, 'delay'):
            self.check()
        moves[1]['end_seconds'] = 3
        self.check()

    def test_competing_results_need_ordered_cuts(self):
        self.reading['responses'] = []
        self.reading['splits'] = [['放下杯子', '拿起杯子']]
        with self.assertRaisesRegex(ValueError, 'split'):
            self.check()
        row = self.log['shots'][0]
        self.log['shots'].append(dict(shot_id='next', moves=[row['moves'].pop()], dialogue_refs=[]))
        self.check()
        self.reading['splits'][0].reverse()
        with self.assertRaisesRegex(ValueError, 'split'):
            self.check()

    def test_response_must_be_unambiguous(self):
        self.log['shots'][0]['moves'][1]['action'] += '拿起杯子'
        with self.assertRaisesRegex(ValueError, 'unique'):
            self.check()

    def test_bad_cue_and_missing_pair_fail_preflight(self):
        for cue in [['unknown', 0, '走', None], ['a', True, '走', None], []]:
            self.reading['responses'] = [cue]
            with self.assertRaisesRegex(ValueError, 'invalid response'):
                self.check()
        self.reading.update(responses=[], splits=[['first']])
        with self.assertRaisesRegex(ValueError, 'invalid split'):
            self.check()

    def performance(self):
        self.reading.update(minimums=[['放下杯子', 1.25, '控制杯底落稳'],
                                      ['拿起杯子', 1, '重新握紧后提起']],
                            motives=[['放下杯子', '依约放好'], ['放下杯子', '放稳才可换手']])
        self.reading['responses'][0][-1] = [0.6, 1.2, '听清请求，待腾出手再拿']

    def test_independent_window_allows_a_beat_after_speech(self):
        self.performance()
        move = self.log['shots'][0]['moves'][1]
        for onset in (1.85, 2.25, 2.45):
            move['start_seconds'] = onset
            self.check()
        self.assertEqual(self.log['responses'][0]['gap_seconds'], 0.2)
        for onset in (1.84, 2.46):
            move['start_seconds'] = onset
            with self.assertRaisesRegex(ValueError, 'window'):
                self.check()

    def test_split_cannot_hide_rushed_or_merged_operations(self):
        self.performance()
        self.reading['responses'] = []
        self.log['shots'][0]['moves'][0]['end_seconds'] = 1.24
        with self.assertRaisesRegex(ValueError, 'minimum'):
            self.check()
        self.reading['minimums'] = [['梅放下', 0.5, '放'], ['杯子。后来', 0.5, '接']]
        self.log['shots'][0]['moves'][0]['action'] += '后来'
        with self.assertRaisesRegex(ValueError, 'separate'):
            self.check()

    def test_motive_must_exist_before_or_at_transfer(self):
        self.performance()
        self.reading['responses'] = []
        self.reading['motives'][0][0] = '拿起杯子'
        with self.assertRaisesRegex(ValueError, 'motive'):
            self.check()
        self.reading['motives'][0][0] = '放下杯子'
        self.log['shots'][0]['moves'][0]['action'] *= 2
        with self.assertRaisesRegex(ValueError, 'motive'):
            self.check()
        self.reading['motives'].pop()
        with self.assertRaisesRegex(ValueError, 'motives'):
            self.check()

    def test_new_reading_needs_well_formed_response_ranges(self):
        self.performance()
        for window in (None, [1, 0, '逆序'], [0, 1, ''], [0, True, '错误']):
            self.reading['responses'][0][-1] = window
            with self.assertRaises(ValueError):
                self.check()

    def test_proposed_performance_is_checked_without_copying_editorial_label(self):
        self.performance()
        self.board['shots'][0]['action'] = '梅放下杯子。'
        for entry in [self.reading['minimums'][1], self.reading['responses'][0]]:
            entry[entry.index('拿起杯子')] = '需补: 拿起杯子'
        self.reading['responses'][0][-1] = [0, 1, '已准备好']
        frozen = copy.deepcopy(self.reading)
        self.check()
        self.assertEqual(self.reading, frozen)
        self.assertEqual(self.log['responses'][0]['action'], '拿起杯子')
        self.reading['responses'][0][2] += '并喝水'
        with self.assertRaisesRegex(ValueError, 'unique'):
            self.check()

    def test_shared_shot_can_show_response_under_prior_beats_line(self):
        case = BoardReviewTests()
        case.setUp()
        reading = case.edit_case()
        case.plan['shots']['shot_1']['parts'] = [2.25, 4.75]
        case.plan['shots']['shot_1']['moves'] = [
            [1.25, '梅放下杯子。'], [2, '后来'], [7, '又拿起杯子。']]
        case.plan['custody'][1][2] = 2
        reading.update(responses=[[case.a['id'], 0, '拿起杯子', [0.6, 0.8, '听见称呼即回应']]],
                       minimums=[], motives=[['放下杯子', '搁稳'], ['放下杯子', '转交']], splits=[])
        _, timeline = case.run_review()
        check_reading(reading, case.board, case.plan, timeline)
        self.assertEqual(timeline['responses'][0]['gap_seconds'], -0.25)
        case.plan['shots']['shot_1']['parts'] = [2, 5]
        with self.assertRaisesRegex(ValueError, 'outside beat'):
            case.run_review()

    def test_one_transfer_can_complete_over_adjacent_moves(self):
        case = BoardReviewTests()
        case.setUp()
        reading = case.edit_case()
        case.plan['shots']['shot_1']['moves'] = [
            [1.25, '梅放下杯子。'], [2, '后来又'], [7, '拿起杯子。']]
        quote = '后来又拿起杯子'
        case.plan['custody'][1][2] = 2
        case.plan['custody'][1][-1] = quote
        reading['transfers'][1][-1] = quote
        reading.update(responses=[], splits=[], minimums=[['后来又', 0.5, '转身'], ['拿起杯子', 1, '握稳']],
                       motives=[['放下杯子', '交付'], [quote, '取回']])
        _, timeline = case.run_review()
        check_reading(reading, case.board, case.plan, timeline)
        for idx, invalid in [(1, quote), (2, '后来拿起杯子'), (2, '放下杯子。后来又拿起杯子')]:
            case.plan['custody'][1][2] = idx
            case.plan['custody'][1][-1] = invalid
            with self.assertRaises(ValueError):
                case.run_review()
