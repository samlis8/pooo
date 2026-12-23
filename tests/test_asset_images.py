import copy
import os
import shutil
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from tools import asset_images as images
from tools.prepare_assets import prepare, read, write

IMAGE = b'P6\n2 2\n255\n' + bytes([220,120,30])*4


def mock_generate(profile, prompt, ratio, paths, *, on_submitted):
    on_submitted('test-local-id')
    return IMAGE


class AssetImageTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        env = patch.dict(os.environ, {'HOME':tmp.name,'USERPROFILE':tmp.name,'REPLICATE_API_TOKEN':'dummy'})
        env.start()
        self.addCleanup(env.stop)
        self.assets = self.root/'assets'
        self.assets.mkdir()
        self.out = self.root/'quote'
        plan = dict(title='雨夜站台', targets=['characters/guide','locations/platform','shots/cut/start'],
                    items=[dict(id=key,target=target,role=role,title=key,preserve='深蓝',vary='照明',
                                usage='雨夜',subject=key,prompt='测试外部素材 '+key) for key,target,role in [
                                    ('guide','characters/guide','image'),
                                    ('set','locations/platform','image'),
                                    ('start','shots/cut/start','boundary'),
                                    ('speaker','characters/guide','voice')]])
        receipt = prepare(plan,{},None,self.assets)
        write(self.assets/'asset-check.json',receipt)
        model = read(images.PROFILES)['profiles'][0]
        self.recipe = dict(style='胶片', profile=model['id'],ratio='9:16',
                           images=[dict(id='guide'),dict(id='set'),dict(id='start',refs=['guide','set'])])
        self.price = images.Decimal(model['price_usd'])
        mock = patch.object(images.provider,'generate',side_effect=mock_generate)
        self.api = mock.start()
        self.addCleanup(mock.stop)

    def approve(self):
        report = images.preview(self.assets,self.recipe,self.out)
        return dict(quote_sha256=report['quote_sha256'],jobs=['guide','set'],
                    approved_refs=[],max_usd=str(2*self.price))

    def test_qwen_currency_and_credential_boundaries(self):
        self.recipe['profile']='qwen-image-2.1-turbo'
        self.recipe['images'][1]['profile']='qwen-image-2.1-pro'
        report=images.preview(self.assets,self.recipe,self.out)
        self.assertEqual(report['total_cny'],'0.45')
        self.assertNotIn('total_usd',report)
        html=(self.out/'index.html').read_text()
        self.assertIn('¥0.45',html)
        self.assertNotIn('US$',html)
        decision=dict(quote_sha256=report['quote_sha256'],jobs=['guide','set'],approved_refs=[])
        for budget, error in [(dict(max_usd='9'),'CNY'),(dict(max_cny='0.34'),'budget'),
                              (dict(max_cny='0.35'),'DASHSCOPE_API_KEY')]:
            with patch.dict(os.environ,DASHSCOPE_API_KEY=''), self.assertRaisesRegex(ValueError,error):
                images.execute(self.assets,self.out,dict(decision,**budget))
        self.api.assert_not_called()
        self.assertFalse((self.out/'run').exists())
        with patch.dict(os.environ,DASHSCOPE_API_KEY='dummy',REPLICATE_API_TOKEN=''), \
                patch.object(images,'save_image',side_effect=lambda data,path:path.write_bytes(data)):
            result=images.execute(self.assets,self.out,dict(decision,max_cny='0.35'))
        self.assertEqual(result['estimated_cny'],'0.35')
        self.assertEqual(self.api.call_count,2)
        self.assertEqual(read(self.out/'run/set.attempt.json')['estimate_cny'],'0.25')

    def test_separate_currency_quotes(self):
        self.recipe['images'][1]['profile']='qwen-image-2.1-pro'
        with self.assertRaisesRegex(ValueError,'separate quotes'):
            images.preview(self.assets,self.recipe,self.out)
        self.assertFalse(self.out.exists())

    def test_offline_total_and_pending(self):
        self.approve()
        q = read(self.out/'quote.json')
        self.assertEqual(images.Decimal(q['total_usd']),3*self.price)
        self.assertEqual(q['jobs'][-1]['pending'],['guide','set'])
        self.assertEqual(q['excluded'],['speaker'])
        self.assertIn('胶片\n测试外部素材 guide',(self.out/'index.html').read_text())
        self.api.assert_not_called()

    def test_preflight_all_jobs_before_spending(self):
        d = self.approve()
        for bad in [dict(max_usd='0'),dict(max_usd='Infinity'),dict(quote_sha256='changed'),
                    dict(jobs=['guide','start']),dict(jobs=['guide','guide']),dict(jobs=['nonexistent'])]:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                images.execute(self.assets,self.out,dict(d,**bad))
        changed = copy.deepcopy(read(images.PROFILES))
        changed['profiles'][0]['price_usd']='99'
        write(self.root/'models.json',changed)
        with patch.object(images,'PROFILES',self.root/'models.json'), self.assertRaises(ValueError):
            images.execute(self.assets,self.out,d)
        self.api.assert_not_called()

    def test_missing_unknown_circular_and_voice_refs_block(self):
        for refs in [['start'],['speaker'],['unknown'],['guide','guide']]:
            recipe=copy.deepcopy(self.recipe)
            recipe['images'][0]['refs']=refs
            with self.assertRaises((ValueError,KeyError)):
                images.estimate(self.assets,recipe)
        self.api.assert_not_called()

    @unittest.skipUnless(shutil.which('ffmpeg'),'needs FFmpeg')
    def test_reuse_only_from_new_reviewed_package(self):
        d = self.approve()
        images.execute(self.assets,self.out,d)
        review = self.out/'run/review'
        self.assertEqual(read(review/'assets.json')['items'][0]['status'],'candidate')
        self.assertEqual(read(self.assets/'assets.json')['items'][0]['status'],'missing')
        with self.assertRaises(FileExistsError):
            images.execute(self.assets,self.out,d)
        next_dir = self.root/'second'
        q = images.preview(review,self.recipe,next_dir)
        self.assertEqual(q['images'],1)
        d.update(quote_sha256=q['quote_sha256'],jobs=['start'])
        with self.assertRaisesRegex(ValueError,'approve exactly'):
            images.execute(review,next_dir,d)
        d['approved_refs']=['guide','set']
        images.execute(review,next_dir,d)
        self.assertEqual([f.name for f in self.api.call_args.args[3]],['guide.png','set.png'])
        self.assertEqual(self.api.call_count,3)
        self.assertEqual(images.estimate(next_dir/'run/review',self.recipe)['jobs'],[])
        (review/'media/guide.png').write_bytes(b'changed')
        with self.assertRaisesRegex(ValueError,'changed asset'):
            images.estimate(review,self.recipe)

    def test_failure_preserves_prediction_id_without_automatic_resubmission(self):
        def fail(*args,on_submitted):
            on_submitted('local-test')
            raise TimeoutError('private')
        self.api.side_effect=fail
        d = self.approve()
        with self.assertRaisesRegex(ValueError,'inspect'):
            images.execute(self.assets,self.out,d)
        receipt=read(self.out/'run/guide.attempt.json')
        self.assertEqual(receipt['prediction_id'],'local-test')
        self.assertNotIn('private',str(receipt))
        self.assertEqual(self.api.call_count,1)

    @unittest.skipUnless(shutil.which('ffmpeg'),'needs FFmpeg')
    def test_upload_copy_change_blocks_entire_batch(self):
        d = self.approve()
        images.execute(self.assets,self.out,d)
        review = self.out/'run/review'
        next_dir = self.root/'second'
        q = images.preview(review,self.recipe,next_dir)
        d.update(quote_sha256=q['quote_sha256'],jobs=['start'],approved_refs=['guide','set'])
        (next_dir/'inputs/guide.png').write_bytes(b'changed')
        with self.assertRaisesRegex(ValueError,'changed upload copy'):
            images.execute(review,next_dir,d)
        self.assertEqual(self.api.call_count,2)

    @unittest.skipUnless(shutil.which('ffmpeg'),'needs FFmpeg')
    def test_generated_candidate_registers_for_unchanged_generation_preview(self):
        import subprocess
        import sys
        from tools.prepare_assets import digest, register
        root = Path(__file__).resolve().parents[1]
        bundle = read(root/'examples/lantern-flf.json')
        src, package, dest, draft = [self.root/x for x in ('src','linked','dest','draft')]
        for folder in (src,package,dest,draft):
            folder.mkdir()
        for key in ('project','story','storyboard','direction'):
            write(src/(key+'.json'),bundle[key])
        style = bundle['project']['visual_style']
        write(src/'visual-style.json',dict(status='confirmed',source='specified',text=style))
        item = dict(id='guide',title='梅',target='characters/mei',role='image',
                    usage='站台',preserve='雨衣',vary='表情',subject='梅',prompt='雨夜站台上的梅')
        write(package/'asset-check.json',prepare(dict(title='站台',items=[item]),{},src,package))
        recipe = dict(self.recipe,images=[dict(id='guide')],style='')
        with self.assertRaisesRegex(ValueError,'conflicting image'):
            images.estimate(package,dict(recipe,style='unapproved'))
        prefix = '【视觉风格】'+style+'\n'
        self.assertTrue(images.estimate(package,recipe)['jobs'][0]['input_preview']['prompt'].startswith(prefix))
        q = images.preview(package,recipe,self.out)
        images.execute(package,self.out,dict(quote_sha256=q['quote_sha256'],jobs=['guide'],
                       approved_refs=[],max_usd=str(self.price)))
        review = self.out/'run/review'
        url = 'https://example.org/guide.png'
        register(dict(manifest_sha256=digest(review/'assets.json'),approved={'guide':url}),review,src,dest)
        self.assertEqual(read(src/'project.json'),bundle['project'])
        bundle['generation']['jobs'][0].update(image_role='reference_image',reference_images=[url])
        write(draft/'generation.json',bundle['generation'])
        subprocess.run([sys.executable,'-B',root/'tools/deliver.py','generation',draft,
                        self.root/'delivered','--locked',dest,'--preview','--assets','mixed'],capture_output=True,check=True)
        requests = read(self.root/'delivered/preview.json')['requests']
        for request in requests:
            self.assertTrue(request['body']['content'][0]['text'].startswith(prefix))
        self.assertEqual(requests[0]['body']['content'][1]['image_url']['url'],url)

    def test_old_approval_does_not_authorize_new_quote(self):
        d = self.approve()
        fresh = self.root/'fresh'
        images.preview(self.assets,self.recipe,fresh)
        with self.assertRaisesRegex(ValueError,'approval does not match'):
            images.execute(self.assets,fresh,d)
        self.api.assert_not_called()

    @unittest.skipUnless(shutil.which('ffmpeg'),'needs FFmpeg')
    def test_large_references_use_reviewed_jpeg_copies(self):
        import random
        data = b'P6\n400 400\n255\n' + random.Random(1).randbytes(400*400*3)
        self.api.side_effect = lambda *args,on_submitted: (on_submitted('mock'),data)[1]
        images.execute(self.assets,self.out,self.approve())
        review = self.out/'run/review'
        next_dir = self.root/'second'
        q = images.preview(review,self.recipe,next_dir)
        self.api.side_effect = mock_generate
        images.execute(review,next_dir,dict(quote_sha256=q['quote_sha256'],jobs=['start'],
                       approved_refs=['guide','set'],max_usd=str(self.price)))
        for path in self.api.call_args.args[3]:
            self.assertEqual(path.parent,next_dir/'inputs')
            self.assertTrue(images.provider._data_uri(path).startswith('data:image/jpeg;base64,'))

    def test_missing_token_does_not_consume_approval(self):
        decision = self.approve()
        with patch.dict(os.environ, {'REPLICATE_API_TOKEN':''}):
            with self.assertRaisesRegex(ValueError, 'REPLICATE_API_TOKEN'):
                images.execute(self.assets,self.out,decision)
        self.assertFalse((self.out/'run').exists())
        self.api.assert_not_called()

    def test_preference_resolved_in_preview_and_per_asset_override_kept(self):
        from tools import pooo_config
        self.recipe.pop('profile')
        with self.assertRaisesRegex(ValueError, 'model'):
            images.preview(self.assets,self.recipe,self.out)
        self.assertFalse((self.root/'.pooo').exists())
        pooo_config.select('image','nano-banana')
        self.recipe['images'][1]['profile']='seedream-4.5'
        images.preview(self.assets,self.recipe,self.out)
        q=read(self.out/'quote.json')
        self.assertEqual([j['profile'] for j in q['jobs']],['nano-banana','seedream-4.5','nano-banana'])
        self.assertEqual(q['recipe']['profile'],'nano-banana')
        self.assertNotIn('dummy',(self.out/'quote.json').read_text())

    def test_qwen3_pro_one_off_and_saved_choice_with_multi_reference_override(self):
        from tools import pooo_config
        model = 'qwen-image-3-pro'
        pooo_config.select('image','seedream-4.5')
        single = dict(profile=model, ratio='9:16', images=[dict(id='guide',ratio='3:4'),dict(id='set')])
        quote = images.estimate(self.assets,single)
        self.assertEqual(quote['total_usd'],'0.08')
        self.assertEqual(pooo_config.preferred('image'),'seedream-4.5')
        self.assertEqual(quote['jobs'][1]['input_preview'],
                         dict(prompt='测试外部素材 set',aspect_ratio='9:16',enable_prompt_expansion=False))

        pooo_config.select('image',model)
        self.assertEqual(pooo_config.status()['image']['variable'],'REPLICATE_API_TOKEN')
        self.recipe.pop('profile')
        with self.assertRaisesRegex(ValueError,'too many reference images'):
            images.preview(self.assets,self.recipe,self.out)
        self.recipe['images'][2]['profile']='seedream-4.5'
        report = images.preview(self.assets,self.recipe,self.out)
        jobs = read(self.out/'quote.json')['jobs']
        self.assertEqual([j['profile'] for j in jobs],[model,model,'seedream-4.5'])
        self.assertEqual(jobs[2]['refs'],['guide','set'])
        self.assertEqual(pooo_config.preferred('image'),model)
        approval = dict(quote_sha256=report['quote_sha256'],jobs=['guide','set'],
                        approved_refs=[],max_usd='0.07')
        with self.assertRaisesRegex(ValueError,'budget'):
            images.execute(self.assets,self.out,approval)
        self.api.assert_not_called()

    def test_changed_saved_model_invalidates_default_estimate(self):
        from tools import pooo_config
        pooo_config.select('image','seedream-4.5')
        self.recipe.pop('profile')
        approval=self.approve()
        pooo_config.select('image','nano-banana')
        with self.assertRaises(ValueError):
            images.execute(self.assets,self.out,approval)
        self.api.assert_not_called()
