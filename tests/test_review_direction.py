import copy
import json
import unittest
from pathlib import Path

from tools.review_direction import check_pair, check_reading, check_revision, check_timeline, duration_risks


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
