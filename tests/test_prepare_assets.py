import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from tools.prepare_assets import digest, prepare, read, register, write


ROOT = Path(__file__).resolve().parents[1]


@unittest.skipUnless(shutil.which('ffmpeg'), 'FFmpeg required')
class AssetTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.src, self.review, self.dest = [self.root / i for i in ('input', 'review', 'output')]
        for folder in (self.src, self.review, self.dest):
            folder.mkdir()
        self.bundle = read(ROOT / 'examples/lantern-flf.json')
        for key in ('project','story','storyboard','direction'):
            write(self.src/(key+'.json'), self.bundle[key])
        self.picture = self.root/'photo.ppm'
        self.picture.write_bytes(b'P6\n2 2\n255\n' + bytes([220,120,30])*4)
        self.item = dict(id='coat', title='A < B', target='characters/mei', role='image',
                         usage='platform', preserve='coat', vary='rain', source='still')
        self.url = 'https://example.org/coat.png'

    def candidate(self, linked=True):
        plan = dict(title='Station', items=[self.item], targets=['characters/mei'])
        result = prepare(plan, {'still':self.picture}, self.src if linked else None, self.review)
        self.assertEqual(result['status'], 'pending_review')
        self.assertIn('A &lt; B', (self.review/'index.html').read_text())
        return dict(manifest_sha256=result['manifest_sha256'], approved={'coat':self.url})

    def test_local_registration_copies_verified_bytes(self):
        selection = dict(self.candidate(), approved={"coat":"local"})
        register(selection, self.review, self.src, self.dest)
        image = self.review/"media/coat.png"
        ref = "pooo-png:" + digest(image)
        self.assertIn(ref, read(self.dest/"project.json")["characters"][0]["reference_images"])
        self.assertEqual((self.dest/"references"/(digest(image)+".png")).read_bytes(), image.read_bytes())

    def test_standalone_cannot_bind_to_unrelated_direction(self):
        selection = self.candidate(False)
        with self.assertRaisesRegex(ValueError, 'upstream'):
            register(selection,self.review,self.src,self.dest)

    def test_reject_stale_or_unapproved(self):
        s = self.candidate()
        for changes in [dict(approved={}), dict(manifest_sha256='wrong'), dict(approved={'coat':'local.png'})]:
            with self.assertRaises(ValueError):
                register(dict(s,**changes),self.review,self.src,self.dest)
        (self.review/'media/coat.png').write_bytes(b'changed')
        with self.assertRaisesRegex(ValueError, 'changed candidate'):
            register(s,self.review,self.src,self.dest)

    def test_comparison_not_selectable(self):
        self.item['role']='comparison'
        with self.assertRaisesRegex(ValueError, 'not an image candidate'):
            register(self.candidate(),self.review,self.src,self.dest)

    def test_no_overwrite_boundary(self):
        self.item.update(role='boundary',target='shots/shot_1/start')
        with self.assertRaisesRegex(ValueError, 'conflicting'):
            register(self.candidate(),self.review,self.src,self.dest)

    def test_external_placeholder_needs_exact_old_url(self):
        self.item.update(role='boundary',target='shots/shot_1/start')
        selection = self.candidate()
        self.assertIn('上游已有边界地址', (self.review/'index.html').read_text())
        selection['replace_unverified']={'coat':'https://example.org/wrong.png'}
        with self.assertRaisesRegex(ValueError, 'stale boundary'):
            register(selection,self.review,self.src,self.dest)
        selection['replace_unverified']['coat']='https://example.com/A.png'
        register(selection,self.review,self.src,self.dest)
        self.assertEqual(read(self.dest/'storyboard.json')['shots'][0]['keyframes'][0]['image_uri'],self.url)
        self.assertEqual(read(self.src/'storyboard.json'),self.bundle['storyboard'])

    def test_ids(self):
        for changes in [dict(target='characters/unknown'),dict(id='../bad'),dict(shots=['unknown'])]:
            with self.subTest(changes=changes), tempfile.TemporaryDirectory() as out:
                with self.assertRaises(ValueError):
                    prepare(dict(items=[dict(self.item,**changes)]),{},self.src,Path(out))

    def test_locked_snapshot_is_rechecked_and_stale_source_blocks(self):
        self.check_snapshot()

    def test_style_survives_registered_direction_copy(self):
        record = dict(text=self.bundle['project']['visual_style'],status='confirmed',source='recommended')
        write(self.src/'visual-style.json',record)
        self.check_snapshot()
        self.assertEqual(read(self.dest/'visual-style.json'),record)
        self.assertEqual(read(self.review/'assets.json')['visual_style'],record['text'])
        self.assertIn('visual-style',read(self.dest/'delivery-check.json')['sha256'])

    def check_snapshot(self):
        notes = {s['shot_id']:dict(entry='a',exit='b',join='c',visible='d',post='e',refs='f',
                                   capture=s['camera_movement']+' | frame',blocks=[])
                 for s in self.bundle['direction']['shots']}
        write(self.src/'handoff.json',dict(shots=notes,scenes={s['scene_id']:'x' for s in self.bundle['storyboard']['shots']}))
        locked = self.root/'direction'
        subprocess.run([sys.executable,'-B',ROOT/'tools/deliver.py','direction',self.src,locked,
                        '--locked',self.src],check=True,capture_output=True)
        self.src = locked
        selection = self.candidate()
        register(selection,self.review,self.src,self.dest)
        receipt = read(self.dest/'delivery-check.json')
        self.assertEqual(receipt['status'],'ready')
        self.assertEqual(receipt['sha256']['project'],digest(self.dest/'project.json'))
        self.assertEqual(read(self.dest/'project.json')['characters'][0]['reference_images'],[self.url])
        self.assertEqual(read(self.src/'project.json'),self.bundle['project'])
        with (locked/'project.json').open('a') as f:
            f.write(' ')
        with self.assertRaisesRegex(ValueError,'unverified'):
            register(selection,self.review,self.src,self.dest)

    def test_approved_copy_passes_unchanged_generation_gate(self):
        original = digest(self.src/'project.json')
        register(self.candidate(),self.review,self.src,self.dest)
        self.assertEqual(original, digest(self.src/'project.json'))
        generation = self.bundle['generation']
        generation['jobs'][0].update(image_role='reference_image',reference_images=[self.url])
        draft = self.root/'draft'
        draft.mkdir()
        write(draft/'generation.json', generation)
        result = subprocess.run([sys.executable,'-B',ROOT/'tools/deliver.py','generation',draft,
                                 self.root/'delivered','--locked',self.dest,'--preview','--assets','existing'],
                                capture_output=True,text=True)
        self.assertEqual(result.returncode,0,result.stdout+result.stderr)
        requests = read(self.root/'delivered/preview.json')['requests']
        self.assertEqual(requests[0]['body']['content'][1]['image_url']['url'],self.url)
