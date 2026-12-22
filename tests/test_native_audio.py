import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from tools.native_audio import compile_prompts

ROOT = Path(__file__).resolve().parents[1]


class NativeTests(unittest.TestCase):
    def setUp(self):
        self.bundle = json.loads((ROOT / 'examples/lantern-flf.json').read_text())
        shots = self.bundle['storyboard']['shots']
        jobs = self.bundle['generation']['jobs']
        self.a, self.b = [s['id'] for s in shots]
        self.j1, self.j2 = [j['id'] for j in jobs]
        scene = self.bundle['story']['scenes'][0]
        self.cid = scene['character_ids'][0]
        beat = scene['beats'][1]
        self.line = dict(text='真的是你吗？', speaker_id=self.cid, tone='疑惑', duration_seconds=2)
        beat['dialogue'] = [self.line]
        self.ref = dict(beat_id=beat['id'], line_index=0, start_seconds=11, end_seconds=13)
        self.timeline = dict(duration_seconds=18, shots=[
            dict(shot_id=self.a, start_seconds=0, end_seconds=10, dialogue_refs=[]),
            dict(shot_id=self.b, start_seconds=10, end_seconds=18, dialogue_refs=[self.ref])])
        self.plan = dict(language='普通话', voices={self.cid: dict(name='梅', timbre='清亮')},
                         cast={self.j1: [self.cid], self.j2: [self.cid]}, visibility={self.b:['on']})

    def compile(self):
        return compile_prompts(self.bundle, self.timeline, self.plan)

    def bridge(self):
        self.ref.update(start_seconds=9, end_seconds=11)
        self.timeline['shots'][0]['dialogue_refs'] = [self.ref]
        self.plan['visibility'][self.a] = ['off']

    def test_bridge_is_one_exact_line(self):
        self.bridge()
        jobs = self.bundle['generation']['jobs']
        jobs[0].update(shot_ids=[self.a,self.b], duration_seconds=18)
        jobs.pop()
        del self.plan['cast'][self.j2]
        gen, track = self.compile()
        prompt = gen['jobs'][0]['prompt']
        self.assertEqual(prompt.count(self.line['text']), 1)
        self.assertIn('9–10秒画外 → 10–11秒画内', prompt)
        self.assertIn('梅（清亮，疑惑）', prompt)
        self.assertEqual(track['line_count'], 1)
        self.bundle['generation'] = gen
        self.assertEqual(self.compile(), (gen, track))

    def test_no_half_line_across_jobs(self):
        self.bridge()
        with self.assertRaisesRegex(ValueError, 'split dialogue'):
            self.compile()

    def test_missing_or_wrong_speaker(self):
        self.plan['voices'] = {'unknown': dict(name='甲', timbre='低沉')}
        with self.assertRaisesRegex(ValueError, 'voice IDs'):
            self.compile()

    def test_missing_cast_or_position(self):
        self.plan['cast'][self.j2] = []
        with self.assertRaisesRegex(ValueError, 'visible speaker'):
            self.compile()
        self.plan['visibility'] = {}
        with self.assertRaisesRegex(ValueError, 'visibility'):
            self.compile()

    def test_missing_image(self):
        self.plan['required_images'] = {self.j1: ['https://example.org/person.png']}
        with self.assertRaisesRegex(ValueError, 'not bound'):
            self.compile()

    def test_repeated_words_use_ids(self):
        first = self.bundle['story']['scenes'][0]['beats'][0]
        first['dialogue'] = [self.line.copy()]
        self.timeline['shots'][0]['dialogue_refs'] = [dict(self.ref,beat_id=first['id'],start_seconds=1,end_seconds=3)]
        self.plan['visibility'][self.a] = ['on']
        gen, report = self.compile()
        self.assertEqual(report['line_count'], 2)
        for job in gen['jobs']:
            self.assertEqual(job['prompt'].count(self.line['text']),1)

    def test_attempts_and_raw_duplicate(self):
        job = self.bundle['generation']['jobs'][1]
        job['attempts'] = [{'number':1}]
        with self.assertRaisesRegex(ValueError,'attempted'):
            self.compile()
        job['attempts'] = []
        job['prompt'] += self.line['text']
        with self.assertRaisesRegex(ValueError,'visual-only'):
            self.compile()

    def test_short_line_inside_action(self):
        self.line['text'] = '走'
        job = self.bundle['generation']['jobs'][1]
        job['prompt'] = '她走向河岸。'
        self.compile()
        job['prompt'] += '她说「走」'
        with self.assertRaisesRegex(ValueError, 'visual-only'):
            self.compile()

    def test_end_to_end(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            src, draft = root/'input', root/'draft'
            src.mkdir()
            draft.mkdir()
            for key, data in self.bundle.items():
                dest = draft if key == 'generation' else src
                (dest/(key+'.json')).write_text(json.dumps(data))
            (src/'editorial-timeline.json').write_text(json.dumps(self.timeline))
            def run(dest):
                return subprocess.run([sys.executable,'-B', ROOT/'tools/deliver.py','generation',draft,
                                       root/dest,'--locked',src,'--preview'],text=True,capture_output=True)
            result = run('blocked')
            self.assertEqual(result.returncode,1)
            self.assertIn('native-plan',result.stdout)
            self.assertFalse((root/'blocked/output.json').exists())
            (draft/'native-plan.json').write_text(json.dumps(self.plan))
            result = run('ok')
            self.assertEqual(result.returncode,0,result.stdout + result.stderr)
            requests = json.loads((root/'ok/preview.json').read_text())['requests']
            self.assertEqual(len(requests),4)
            for r in requests:
                prompt = r['body']['content'][0]['text']
                self.assertIn('环境：雨声',prompt)
                if r['job_id']==self.j2:
                    self.assertIn('1–3秒画内',prompt)
                    self.assertEqual(prompt.count(self.line['text']),1)
                self.assertIs(r['body']['generate_audio'], True)
            bundle = json.loads((root/'ok/output.json').read_text())
            job = bundle['generation']['jobs'][1]
            original = job['prompt']
            for missing in ('【原生音画】', self.line['text']):
                job['prompt'] = original.replace(missing, '')
                path = root/'incomplete.json'
                path.write_text(json.dumps(bundle))
                result = subprocess.run([sys.executable, '-B', ROOT/'tools/adapters.py', path],
                                        capture_output=True, text=True)
                self.assertNotEqual(result.returncode, 0)
                self.assertIn('native', result.stderr)
                self.assertFalse(result.stdout)
