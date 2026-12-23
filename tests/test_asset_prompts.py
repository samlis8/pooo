import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from tools import asset_images as images
from tools.prepare_assets import prepare, read, write

STYLE = '二维都市国漫，精致线稿、鲜明色彩、夸张喜剧表情'


def brief(key, target, subject, prompt, **fields):
    return dict(id=key, target=target, title=key, role='boundary' if target.startswith('shots/') else 'image',
                usage='test', preserve=subject, vary='光线', subject=subject, prompt=prompt, **fields)


class PromptTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.package = self.root/'assets'
        self.recipe = dict(profile='seedream-4.5', ratio='3:4', style=STYLE)
        self.bag = brief('bag','props/bag','购物袋','素白购物袋，双提耳，空袋。',avoid_terms=['刷柄'])
        self.road = brief('road','locations/road','公交车','公交车侧门与路缘，蓝色车窗。',required_terms=['侧门'])
        self.actor = brief('actor','characters/a','女主','女主全身，正侧背三视图，米色外套。')

    def build(self, *items):
        self.package.mkdir()
        plan = dict(title='test',targets=[i['target'] for i in items],items=list(items))
        write(self.package/'asset-check.json',prepare(plan,{},None,self.package))
        self.recipe['images'] = [dict(id=i['id']) for i in items]

    def test_style_scope_and_preview_match(self):
        self.build(self.bag,self.road,self.actor,
                   dict(self.actor,id='smile',kind='expression',prompt='女主微笑侧脸'),
                   brief('cut','shots/x/start','女主','女主抓住立杆，左手在上'))
        images.preview(self.package,self.recipe,self.root/'quote')
        q = read(self.root/'quote/quote.json')
        self.assertIn('人物表情', (self.root/'quote/index.html').read_text())
        self.assertEqual([j['kind'] for j in q['jobs']],['prop','scene','character','expression','keyframe'])
        for j in q['jobs']:
            self.assertEqual(j['prompt'],j['input_preview']['prompt'])
            self.assertIn('精致线稿、鲜明色彩',j['prompt'])
            self.assertEqual('夸张喜剧表情' in j['prompt'],j['id'] in ('smile','cut'))
        self.assertEqual(q['recipe']['style'],STYLE)

    def test_missing_subject_at_inventory(self):
        self.road.update(title='夜路 · 公交车旁',prompt='路缘侧望车身，中央留双人空间。')
        with self.assertRaisesRegex(ValueError,'road.*公交车'):
            self.build(self.road)

    def test_recipe_cannot_bypass_manifest(self):
        self.build(self.bag,self.road)
        for key,body,term in [('bag','购物袋深可容刷柄','刷柄'),('road','侧门','公交车'),
                              ('road','公交车站','侧门'),('road','没有公交车，侧门','公交车'),('bag','购物袋，夸张喜剧表情','表情')]:
            with self.subTest(body=body), self.assertRaisesRegex(ValueError,key+'.*'+term):
                images.preview(self.package,dict(self.recipe,images=[dict(id=key,prompt=body)]),self.root/'bad')
        self.assertFalse((self.root/'bad').exists())

    def test_invalid_constraints(self):
        for i, fields in enumerate([dict(kind='expression'),dict(kind='typo'),dict(subject=' '),
                       dict(required_terms='白'),dict(avoid_terms=['']),dict(required_terms=[42])]):
            with self.subTest(fields=fields), self.assertRaisesRegex(ValueError,'bag'):
                self.build(dict(self.bag,**fields))
            self.package = self.root/f'test{i}'

    def test_linked_style_legacy_prefix_and_no_subject(self):
        self.build(self.bag)
        m = read(self.package/'assets.json')
        del m['items'][0]['subject']
        write(self.package/'assets.json',dict(m,visual_style=STYLE))
        write(self.package/'asset-check.json',dict(manifest_sha256=images.digest(self.package/'assets.json')))
        for prefix in ('【视觉风格】'+STYLE+'\n',STYLE+'。'):
            self.recipe['images'][0]['prompt'] = prefix+self.bag['prompt']
            j = images.estimate(self.package,self.recipe)['jobs'][0]
            self.assertEqual(j['prompt'].count('二维都市国漫'),1)
            self.assertNotIn('夸张喜剧表情',j['prompt'])
            self.assertTrue(j['warnings'])
        self.recipe['images'][0]['prompt']='【视觉风格】新画风\n购物袋'
        with self.assertRaisesRegex(ValueError,'conflicting'):
            images.estimate(self.package,self.recipe)

    def test_legacy_preview_does_not_authorize_missing_subject(self):
        self.build(self.road)
        manifest = read(self.package/'assets.json')
        del manifest['items'][0]['subject']
        write(self.package/'assets.json',manifest)
        write(self.package/'asset-check.json',dict(manifest_sha256=images.digest(self.package/'assets.json')))
        out = self.root/'quote'
        report = images.preview(self.package,self.recipe,out)
        approval = dict(quote_sha256=report['quote_sha256'],jobs=['road'],max_usd='0.04',approved_refs=[])
        with patch.object(images.provider,'generate') as api, self.assertRaisesRegex(ValueError,'road.*subject'):
            images.execute(self.package,out,approval)
        api.assert_not_called()
        self.assertFalse((out/'run').exists())

    def test_new_brief_requires_subject(self):
        del self.road['subject']
        with self.assertRaisesRegex(ValueError,'road.*subject'):
            self.build(self.road)

    def test_english_and_style_only(self):
        self.build(brief('street','locations/street','bus','Empty BUS interior, steel pole'))
        self.recipe['style']='Ink drawing, exaggerated facial expressions'
        j=images.estimate(self.package,self.recipe)['jobs'][0]
        self.assertIn('Ink drawing',j['prompt'])
        self.assertNotIn('facial expressions',j['prompt'])
        for body in ['busy street','no bus','【视觉风格】Ink drawing, exaggerated facial expressions\n']:
            self.recipe['images'][0]['prompt']=body
            with self.assertRaises(ValueError):
                images.estimate(self.package,self.recipe)

    def test_preflight_before_provider(self):
        self.build(self.bag)
        out=self.root/'quote'
        images.preview(self.package,self.recipe,out)
        q=read(out/'quote.json')
        q['recipe']['images'][0]['prompt']='购物袋，刷柄'
        write(out/'quote.json',q)
        decision=dict(quote_sha256=images.digest(out/'quote.json'),jobs=['bag'],max_usd='0.04',approved_refs=[])
        with patch.object(images.provider,'generate') as api, self.assertRaisesRegex(ValueError,'刷柄'):
            images.execute(self.package,out,decision)
        api.assert_not_called()
        self.assertFalse((out/'run').exists())

    def test_linked_export_round_trip(self):
        src = self.root/'direction'
        src.mkdir()
        bundle = read(Path(__file__).resolve().parents[1]/'examples/lantern-flf.json')
        bundle['project']['visual_style'] = STYLE
        bundle['project']['props'] = [dict(id='bag',description='购物袋',reference_images=[])]
        for section in ('project','story','storyboard','direction'):
            write(src/(section+'.json'),bundle[section])
        write(src/'visual-style.json',dict(status='confirmed',source='specified',text=STYLE))
        self.package.mkdir()
        plan = dict(title='test',items=[self.bag])
        write(self.package/'asset-check.json',prepare(plan,{},src,self.package))
        exported = read(self.package/'assets.json')
        self.assertEqual(exported['visual_style'],STYLE)
        prompt = exported['items'][0]['prompt']
        self.assertIn('精致线稿',prompt)
        self.assertNotIn('夸张喜剧表情',prompt)
        self.assertIn('双提耳',(self.package/'index.html').read_text())
        job = images.estimate(self.package,dict(self.recipe,images=[dict(id='bag')]))['jobs'][0]
        self.assertEqual(job['prompt'],prompt)
        self.assertEqual(job['warnings'],[])

    def test_constraints_for_framing_and_seating(self):
        self.actor['required_terms']=['全身','双脚入画']
        self.actor['prompt']+='双脚入画。'
        hall=brief('hall','locations/hall','长椅','同一张双人长椅，后方竖窗框居中。',
                   required_terms=['双人','竖窗框'])
        self.build(self.actor,hall)
        for key,body,term in [('actor','女主全身正面','双脚入画'),('hall','长椅两张，竖窗框','双人')]:
            with self.subTest(key=key), self.assertRaisesRegex(ValueError,term):
                images.estimate(self.package,dict(self.recipe,images=[dict(id=key,prompt=body)]))

    def test_mixed_cue_warns_without_erasing_medium(self):
        self.build(self.bag)
        self.recipe['style']='水墨线条配夸张表情'
        images.preview(self.package,self.recipe,self.root/'mixed')
        html=(self.root/'mixed/index.html').read_text()
        self.assertIn('水墨线条配夸张表情',html)
        self.assertIn('需复核',html)

    def test_turnaround_proportions_and_wardrobe_survive_override(self):
        self.actor.update(prompt='女主，米色外套双肩穿稳，袖口翻折。同一人全身三视图，头顶与鞋底完整入画。',
                          required_terms=['双肩穿稳','袖口翻折'], avoid_terms=['滑肩'])
        self.build(self.actor)
        exported = read(self.package/'assets.json')['items'][0]['prompt']
        self.assertIn('膝',exported)
        self.assertIn('肩线',exported)
        self.assertIn('门襟',exported)
        self.recipe['images'][0]['prompt']='女主，米色外套双肩穿稳，袖口翻折。'
        job=images.estimate(self.package,self.recipe)['jobs'][0]
        self.assertIn('三视图',job['prompt'])
        self.assertIn('膝',job['input_preview']['prompt'])
        self.assertTrue(job['warnings'])  # Portrait canvas squeezes three views.
        for bad in ['女主，袖口翻折。','女主双肩穿稳，袖口翻折，侧面滑肩。']:
            self.recipe['images'][0]['prompt']=bad
            with self.assertRaises(ValueError):
                images.estimate(self.package,self.recipe)

    def test_isolated_prop_fills_frame_once(self):
        self.bag['prompt']+='浅灰背景，单件静物完整入画，四周留白。'
        self.build(self.bag)
        exported=read(self.package/'assets.json')['items'][0]['prompt']
        self.assertIn('四角',exported)
        job=images.estimate(self.package,self.recipe)['jobs'][0]
        self.assertEqual(job['prompt'], '二维都市国漫，精致线稿、鲜明色彩\n'+exported)
        self.assertEqual(job['prompt'].count('四角'),1)
        self.assertNotIn('街景',job['prompt'])
        self.assertFalse(job['warnings'])

    def test_explicit_layout_cannot_be_dropped_by_recipe(self):
        self.bag.update(layout='isolated',avoid_terms=['街景'])
        self.build(self.bag)
        self.recipe['images'][0].update(prompt='购物袋，白色底。')
        self.assertIn('四角',images.estimate(self.package,self.recipe)['jobs'][0]['prompt'])
        self.recipe['images'][0]['prompt']='购物袋，四周是街景'
        with self.assertRaisesRegex(ValueError,'bag.*街景'):
            images.estimate(self.package,self.recipe)

    def test_composition_scope(self):
        self.build(dict(self.actor,layout='custom',prompt='女主，刻意滑肩的全身三视图'),
                   dict(self.actor,id='detail',prompt='女主半身正面'),
                   dict(self.actor,id='face',kind='expression',prompt='女主表情全身三视图'),
                   dict(self.bag,prompt='街景中手持购物袋'),
                   brief('cut','shots/s/start','购物袋','窗前的购物袋，单件静物'))
        for j in images.estimate(self.package,self.recipe)['jobs']:
            self.assertNotIn('门襟',j['prompt'])
            self.assertNotIn('四角',j['prompt'])

    def test_incompatible_layout(self):
        with self.assertRaisesRegex(ValueError,'bag.*layout'):
            self.build(dict(self.bag,layout='turnaround'))

    def test_english_layout_and_landscape(self):
        self.build(brief('coat','characters/a','guide','Full-body turnaround of a guide in a blue coat fitted over both shoulders.'),
                   brief('pen','props/pen','pen','Isolated pen on white.',layout='isolated'))
        self.recipe.update(style='Ink drawing',ratio='16:9')
        actor,prop=images.estimate(self.package,self.recipe)['jobs']
        self.assertIn('knees',actor['prompt'])
        self.assertFalse(actor['warnings'])
        self.assertIn('corners',prop['prompt'])

    def test_shoulder_length_hair_is_not_a_wardrobe_lock(self):
        self.actor['prompt']='女主，深棕长发自然披肩，米色翻领外套敞开。全身三视图。'
        self.build(self.actor)
        self.recipe['ratio']='16:9'
        job=images.estimate(self.package,self.recipe)['jobs'][0]
        self.assertTrue(any('外套' in w for w in job['warnings']))
        self.assertEqual(job['prompt'].count('髋到膝'),1)

    def test_background_conflict_and_negative_layout(self):
        self.build(dict(self.bag,layout='isolated',prompt='购物袋，放在街景前的背景板上。'),
                   dict(self.actor,prompt='女主半身，不要全身三视图。'))
        bag,portrait=images.estimate(self.package,self.recipe)['jobs']
        self.assertTrue(any('背景' in w for w in bag['warnings']))
        self.assertNotIn('膝',portrait['prompt'])

    def test_added_text_cannot_satisfy_required_terms(self):
        self.build(dict(self.actor,layout='turnaround',prompt='女主，衣服肩线对齐。',required_terms=['肩线']))
        self.recipe['images'][0]['prompt']='女主全身三视图。'
        with self.assertRaisesRegex(ValueError,'actor.*肩线'):
            images.estimate(self.package,self.recipe)
