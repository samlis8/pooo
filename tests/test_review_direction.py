import copy
import json
import unittest
from pathlib import Path

from tools.review_direction import NOTES, check_continuity, check_findings, check_windows, inspect_pair
from tools.review_direction import check_pair, check_reading, check_revision, check_timeline, duration_risks
from tools.review_direction import check_playback, playback_issues


class DirectionTests(unittest.TestCase):
    def setUp(self):
        data = json.loads((Path(__file__).resolve().parents[1] / 'examples/lantern.json').read_text())
        self.story, self.board = data['story'], data['storyboard']
        self.input = self.story, self.board
        self.reading = {'shot_1': ['倒影', '能看见倒影吗？', ['assets']]}
        self.note = dict(entry='左', exit='右', join='开场', visible='水面反光',
                         capture='固定', post='雨声', refs='缺少站台照', blocks=[['assets', '补站台照']])
        self.pair = data['direction'], {'scenes': {'scene_1': '站台'}, 'shots': {'shot_1': self.note}}
        self.audit = {'shot_1': ['kept', '倒影留在右下角']}

    def test_frozen_source_anchor(self):
        check_reading(self.board, self.reading)
        self.reading['shot_1'][0] = '不存在'
        with self.assertRaises(ValueError):
            check_reading(self.board, self.reading)

    def test_handoff_and_prop_coverage(self):
        check_pair(*self.input, *self.pair)
        self.note['post'] = ' '
        with self.assertRaises(ValueError):
            check_pair(*self.input, *self.pair)
        self.note['post'] = '雨声'
        self.pair[0]['shots'][0]['blocking']['prop_states'].append(dict(prop_id='extra', state='地面'))
        with self.assertRaises(ValueError):
            check_pair(*self.input, *self.pair)

    def test_no_paper_repair_or_dropped_block(self):
        old = copy.deepcopy(self.pair)
        self.audit['shot_1'][0] = 'revised'
        with self.assertRaises(ValueError):
            check_revision(old, self.pair, self.reading, self.audit)
        self.note['blocks'] = []
        with self.assertRaises(ValueError):
            check_revision(old, self.pair, self.reading, self.audit)
        self.note['blocks'] = [['assets', '确认站台参考']]
        self.pair[0]['shots'][0]['focus'] = '跟反光'
        self.assertIn('focus', check_revision(old, self.pair, self.reading, self.audit)['shot_1'])
        self.audit['shot_1'][0] = 'kept'
        with self.assertRaises(ValueError):
            check_revision(old, self.pair, self.reading, self.audit)

    def test_local_duration_partition_is_only_a_necessary_condition(self):
        self.assertTrue(duration_risks({'a': 1.3, 'b': 2.7})['grouping_possible'])
        self.assertFalse(duration_risks({'a': 4, 'b': 11.5, 'c': 4.5})['grouping_possible'])
        self.assertFalse(duration_risks({'a': 7.1})['grouping_possible'])
        self.assertEqual(duration_risks({'a': 4, 'b': 15, 'c': 3})['single_incompatible'], ['c'])

    def test_line_crossing_cut_needs_identical_carry(self):
        self.story['scenes'][0]['beats'][0]['dialogue'] = [dict(duration_seconds=2)]
        line = dict(beat_id='beat_01', line_index=0, start_seconds=1, end_seconds=3)
        row = dict(shot_id='a', start_seconds=0, end_seconds=2, dialogue_refs=[line])
        board = dict(shots=[dict(id='a', duration_seconds=2), dict(id='b', duration_seconds=5)])
        log = dict(duration_seconds=7, shots=[row, dict(row, shot_id='b', start_seconds=2, end_seconds=7)])
        check_timeline(self.story, board, log)
        log['shots'][1]['dialogue_refs'] = []
        with self.assertRaises(ValueError):
            check_timeline(self.story, board, log)

    def test_stale_move_or_gap(self):
        move = dict(action=self.board['shots'][0]['action'], start_seconds=0, end_seconds=7)
        row = dict(shot_id='shot_1', start_seconds=0, end_seconds=7, dialogue_refs=[], moves=[move])
        log = dict(duration_seconds=7, shots=[row])
        check_timeline(self.story, self.board, log)
        for patch in [dict(start_seconds=1), dict(action='different')]:
            row['moves'] = [dict(move, **patch)]
            with self.assertRaises(ValueError):
                check_timeline(self.story, self.board, log)


class WindowTests(unittest.TestCase):
    def setUp(self):
        self.board = dict(shots=[dict(id=k, keyframes=[dict(moment='start', description='车票在左手')])
                                 for k in 'xy'])
        self.reading = {k: ['车票', '换手？', []] for k in 'xy'}
        self.windows = {k: dict(entry=[0, 'continue', '车票在左手'], move='停住', control=[
            ['ticket', None if k == 'x' else 'L', 'L', 'L', 'same']], results=[]) for k in 'xy'}
        self.log = dict(shots=[dict(moves=[dict(action='停住', end_seconds=i+1)]) for i in range(2)])

    def check(self):
        return check_windows(self.board, self.log, self.reading, self.windows)

    def test_established_frame_versus_replay(self):
        self.check()
        self.windows['y']['entry'][1] = 'conflict'
        with self.assertRaisesRegex(ValueError, 'owner'):
            self.check()
        self.reading['y'][2].append('storyboard')
        self.check()
        self.windows['y']['entry'][2] = '在右手'
        with self.assertRaisesRegex(ValueError, 'first-frame'):
            self.check()

    def test_transfer_cannot_jump_back_across_cut(self):
        row = self.windows['y']['control'][0]
        row[2:] = ['R', 'R', 'same']
        with self.assertRaisesRegex(ValueError, 'at cut'):
            self.check()
        row[-1] = 'jump'
        self.check()
        self.log['shots'][1]['moves'].append(dict(action='换手', end_seconds=3, custody=[
            dict(item='ticket', source='L', destination='R')]))
        row[2:] = ['L', 'R', 0]
        with self.assertRaisesRegex(ValueError, 'expected control'):
            self.check()
        row[-1] = 1
        self.check()
        row[1] = 'R'
        with self.assertRaisesRegex(ValueError, 'previous exit'):
            self.check()

    def test_partial_frame_or_wrong_move_is_not_evidence(self):
        self.windows['y']['entry'][2] = '车票'
        with self.assertRaisesRegex(ValueError, 'first-frame'):
            self.check()
        self.windows['y']['entry'][2] = '车票在左手'
        self.windows['y']['move'] = '跑开'
        with self.assertRaisesRegex(ValueError, 'incoming move'):
            self.check()

    def test_held_item_absent_from_next_registration(self):
        self.windows['x']['control'][0][2:] = ['counter', '@a:left', 0]
        self.log['shots'][0]['moves'][0]['custody'] = [
            dict(item='ticket', source='counter', destination='@a:left')]
        self.windows['y']['control'] = []
        with self.assertRaisesRegex(ValueError, 'missing continuing control'):
            self.check()
        self.windows['y']['control'] = [['ticket', '@a:left', '@a:left', '@a:left', 'same']]
        self.check()

    def test_action_only_transfer_requires_evidence(self):
        row = self.windows['y']['control'][0]
        row[3:] = ['R', [0, '交到右手']]
        with self.assertRaisesRegex(ValueError, 'transfer quote'):
            self.check()
        self.windows['y']['move'] = self.log['shots'][1]['moves'][0]['action'] = '交到右手'
        self.check()

    def test_early_arrival_must_cover_the_finish(self):
        self.windows['y']['results'] = [0]
        coverage = self.check()
        shot = dict(shot_id='y', performance='夹票')
        note = {}
        pair = dict(shots=[shot]), dict(shots={'y': note})
        log = dict(shots=[dict(shot_id='y', dialogue_refs=[])])
        for camera, early in [('1.6秒停在成品，2倍镜', True), ('1.6秒到手边，拍到2.0秒', False)]:
            shot['camera_movement'] = camera
            note['capture'] = camera + ' | 手部'
            issues, _ = inspect_pair(pair, log, coverage)
            self.assertEqual('camera_movement' in issues.get('y', {}), early)


class ContinuityTests(unittest.TestCase):
    def setUp(self):
        self.plan = ['keep', '待确认后左手一直持车票', '更正落幅持手', ['右手持票']]
        self.control = ['ticket', 'L', 'L', 'L', 'conflict']
        self.windows = {'x': dict(entry=[0, 'continue', '握紧'], control=[self.control])}
        self.decisions = {'x': ['sustain', '掌心持续加力，无须松开', {'ticket': self.plan}]}
        self.move = dict(action='握紧')
        self.log = dict(shots=[dict(shot_id='x', moves=[self.move], dialogue_refs=[])])

    def check(self):
        check_continuity(self.windows, self.log, self.decisions)

    def test_sustained_pressure_is_independent_of_prop_conflict(self):
        self.check()
        self.windows['x']['entry'][1] = 'conflict'
        with self.assertRaisesRegex(ValueError, 'continuation'):
            self.check()

    def test_no_missing_or_contradictory_branch(self):
        self.decisions['x'][2].clear()
        with self.assertRaisesRegex(ValueError, 'one plan'):
            self.check()
        self.decisions['x'][2]['ticket'] = self.plan
        self.plan[1] += '或右手持票'
        with self.assertRaisesRegex(ValueError, 'contradictory'):
            self.check()

    def test_transfer_cannot_be_invented_or_backdated(self):
        self.control[3] = 'R'
        with self.assertRaisesRegex(ValueError, 'keep'):
            self.check()
        self.plan[:2] = ['transfer', '左手交到右手']
        with self.assertRaisesRegex(ValueError, 'matching move'):
            self.check()
        self.move['custody'] = [dict(item='ticket', source='L', destination='R')]
        self.check()
        self.control[1] = 'R'
        with self.assertRaisesRegex(ValueError, 'across cut'):
            self.check()

    def test_blocked_plan_requires_one_local_insertion(self):
        self.plan[:3] = ['blocked', '待补交票动作', '本镜开始前补交票']
        with self.assertRaisesRegex(ValueError, 'one proposed insertion'):
            self.check()
        self.plan.append(['x', 0])
        self.check()
        for invalid in [['unknown', 0], ['x', -1], ['x', 2]]:
            self.plan[-1] = invalid
            with self.assertRaisesRegex(ValueError, 'invalid insertion'):
                self.check()

    def test_stale_exit_and_nested_state_even_with_updated_positions(self):
        clause = self.plan[1]
        prop = dict(state='右手持票')
        shot = dict(shot_id='x', performance='等车', camera_movement='固定',
                    blocking=dict(positions=clause, prop_states=[prop]))
        note = dict.fromkeys(NOTES, clause)
        note.update(exit='右手持票', blocks=[], capture='固定 | 等车')
        pair = dict(shots=[shot]), dict(shots={'x': note})
        issues, _ = inspect_pair(pair, self.log, decisions=self.decisions)
        self.assertEqual(set(issues['x']), {'handoff.exit', 'blocking.prop_states.0.state'})
        findings = {'x': ['交接未同步', [[k, '右手持票', '冲突'] for k in issues['x']], ['storyboard']]}
        before = copy.deepcopy(pair)
        note['exit'] = clause
        prop['state'] = clause
        with self.assertRaisesRegex(ValueError, 'source correction'):
            inspect_pair(pair, self.log, decisions=self.decisions, final=True)
        note['blocks'] = [['storyboard', '右手持票与起态冲突。更正落幅持手']]
        check_findings(before, {'x': ['', '', ['storyboard']]}, findings, issues, pair)
        self.assertFalse(inspect_pair(pair, self.log, decisions=self.decisions, final=True)[0])


class PlaybackTests(unittest.TestCase):
    def setUp(self):
        self.cut = '门闩解除后才推门，1秒开始推门'
        self.beat = [0, 'change', '2秒门还在打开', '3秒门全开', ['2秒门已全开']]
        self.plan = {'a': dict(cut='', reject=[], beats=[[0, 'hold', '0秒仍握把手', '', ['重新触碰把手']]]),
                     'b': dict(cut=self.cut, reject=['直接穿门'], beats=[
                         [0, 'change', '1秒开始推门', '3秒门全开', ['1秒门全开']], self.beat])}
        self.log = dict(shots=[dict(shot_id=k, start_seconds=i,
                                    moves=[dict(start_seconds=i, end_seconds=3 if i else 1, action='松开把手')],
                                    dialogue_refs=[dict(start_seconds=2)] if i else [])
                               for i, k in enumerate('ab')])
        self.decisions = {'a': ['new', '等', {}], 'b': ['impossible', '门还上锁', {}]}
        self.shot = dict(shot_id='b', performance='1秒开始推门，2秒门还在打开，3秒门全开')
        self.pair = (dict(shots=[dict(shot_id='a', performance='0秒仍握把手', transition_out=self.cut), self.shot]),
                     dict(shots={k: dict.fromkeys(NOTES, self.cut) for k in 'ab'}))
        self.pair[1]['shots']['a']['entry'] = '0秒仍握把手'
        self.windows = {k: dict(entry=[0]) for k in 'ab'}

    def check(self):
        check_playback(self.log, self.decisions, self.plan, self.windows)
        return playback_issues(self.pair, self.log, self.plan)

    def test_cut_requires_both_sides_and_no_bypass(self):
        self.assertFalse(self.check())
        self.pair[0]['shots'][0]['transition_out'] += '，直接穿门'
        self.pair[1]['shots']['b']['join'] = '推门'
        self.assertEqual(set(self.check()), {'a', 'b'})
        self.plan['b']['cut'] = ''
        with self.assertRaisesRegex(ValueError, 'incoming cut'):
            self.check()

    def test_disputed_entry_and_performance_must_share_one_proposal(self):
        self.plan['b']['cut'] = '改为门始终敞开'
        with self.assertRaisesRegex(ValueError, 'conditional onset'):
            self.check()

    def test_incoming_restriction_does_not_erase_prior_state(self):
        self.plan['b']['reject'] = ['仍握把手']
        self.assertFalse(self.check())
        self.pair[1]['shots']['b']['join'] += '仍握把手'
        self.assertIn('handoff.join', self.check()['b'])

    def test_completion_and_speech_have_distinct_times(self):
        self.beat[3] = '2秒开完'
        with self.assertRaisesRegex(ValueError, 'result'):
            self.check()
        self.beat[3] = '3秒门全开'
        self.shot['performance'] = '1秒开始推门，3秒门全开，2秒门还在打开'
        self.assertIn('performance', self.check()['b'])
        self.plan['b']['beats'].pop()
        with self.assertRaisesRegex(ValueError, 'spoken onset'):
            self.check()

    def test_retouch_needs_earlier_separation(self):
        self.beat[1] = 'retouch'
        self.beat.append([1, '松开把手'])
        self.log['shots'][1]['moves'].insert(0, dict(start_seconds=1, end_seconds=2, action='松开把手'))
        self.log['shots'][1]['moves'][1]['start_seconds'] = 2
        self.plan['b']['beats'][0][3] = '2秒松开'
        self.shot['performance'] = '1秒开始推门，2秒松开，2秒门还在打开，3秒门全开'
        self.beat[0] = 1
        with self.assertRaisesRegex(ValueError, 'separation'):
            self.check()
        self.beat[-1][0] = 0
        self.assertFalse(self.check())

    def test_sustained_contact_cannot_be_restarted_in_handoff(self):
        self.assertFalse(self.check())
        self.pair[1]['shots']['a']['visible'] = '重新触碰把手'
        self.assertIn('handoff.visible', self.check()['a'])

    def test_silent_opening_cannot_be_skipped(self):
        self.plan['a']['beats'] = []
        with self.assertRaisesRegex(ValueError, 'opening'):
            self.check()


class RepairTests(unittest.TestCase):
    def setUp(self):
        self.shot = dict(shot_id='x', performance='等人走过才说', camera_movement='固定',
                         blocking={'positions': '左侧'})
        self.note = dict(capture='固定 | 水面分层', blocks=[])
        self.pair = dict(shots=[self.shot]), dict(shots={'x': self.note})
        self.reading = {'x': ['走', '什么时候开口？', []]}
        self.findings = {'x': ['边走边说', [['performance', '等人走过才说', '应在行走中开口']], []]}

    def test_log_only_or_appended_disclaimer_does_not_repair_body(self):
        final = copy.deepcopy(self.pair)
        final[1]['shots']['x']['post'] = '行走中开始对白'
        for line in ['等人走过才说', '等人走过才说，注意实际早一点']:
            final[0]['shots'][0]['performance'] = line
            with self.assertRaisesRegex(ValueError, 'performance'):
                check_findings(self.pair, self.reading, self.findings, {}, final)
        final[0]['shots'][0]['performance'] = '行走中开口'
        check_findings(self.pair, self.reading, self.findings, {}, final)

    def test_wrong_field_or_stale_camera(self):
        self.note['capture'] = '推近 | 水面分层'
        issues, _ = inspect_pair(self.pair, None)
        self.assertIn('handoff.capture', issues['x'])
        with self.assertRaisesRegex(ValueError, 'capture'):
            check_findings(self.pair, self.reading, self.findings, issues)
        self.findings['x'][1].append(['handoff.capture', '推近', '与固定冲突'])
        check_findings(self.pair, self.reading, self.findings, issues)
        self.findings['x'][1][0][0] = 'blocking.positions'
        with self.assertRaisesRegex(ValueError, 'positions'):
            check_findings(self.pair, self.reading, self.findings, issues)

    def test_carry_is_not_a_second_onset_or_block(self):
        ref = dict(beat_id='b', line_index=0, start_seconds=2, end_seconds=4)
        row = dict(shot_id='x', start_seconds=0, end_seconds=3, dialogue_refs=[ref])
        timeline = dict(shots=[row,dict(row,shot_id='y',start_seconds=3,end_seconds=6)])
        self.pair[0]['shots'].append(dict(self.shot,shot_id='y',performance='续上句'))
        self.pair[1]['shots']['y'] = dict(self.note)
        for time in ('12秒','2.5秒','只有续音'):
            self.shot['performance'] = time
            self.assertEqual(set(inspect_pair(self.pair,timeline)[0]), {'x'})
        self.shot['performance'] = '2.00 秒边走边说'
        issues, bridges = inspect_pair(self.pair,timeline)
        self.assertEqual(issues,{})
        self.assertEqual(len(bridges),1)
        self.assertEqual(bridges[0]['carry_seconds'],1)

    def test_unwarranted_block_or_omission(self):
        self.findings['x'][1] = []
        self.note['blocks'] = [['storyboard', '要求取消正常的声音延续']]
        with self.assertRaisesRegex(ValueError, 'owner'):
            check_findings(self.pair, self.reading, self.findings, {}, self.pair)
        self.note['blocks'] = []
        self.reading['x'][2] = ['assets']
        with self.assertRaisesRegex(ValueError, 'owner'):
            check_findings(self.pair, self.reading, self.findings, {})
