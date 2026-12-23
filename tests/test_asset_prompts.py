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
        bodies = {i['id']: i['prompt'] for i in read(self.package/'assets.json')['items']}
        for j in q['jobs']:
            self.assertEqual(j['prompt'],j['input_preview']['prompt'])
            self.assertIn('精致线稿、鲜明色彩',j['prompt'])
            self.assertEqual(j['prompt'],STYLE+'\n'+bodies[j['id']])
        self.assertEqual(q['recipe']['style'],STYLE)

    def test_missing_subject_at_inventory(self):
        self.road.update(title='夜路 · 公交车旁',prompt='路缘侧望车身，中央留双人空间。')
        with self.assertRaisesRegex(ValueError,'road.*公交车'):
            self.build(self.road)

    def test_recipe_cannot_bypass_manifest(self):
        self.build(self.bag,self.road)
        for key,body,term in [('bag','购物袋深可容刷柄','刷柄'),('road','侧门','公交车'),
                              ('road','公交车站','侧门'),('road','没有公交车，侧门','公交车')]:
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
            self.assertTrue(j['prompt'].startswith('【视觉风格】'+STYLE+'\n'))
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
        self.assertIn('facial expressions',j['prompt'])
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
        for invalid in ('水墨', '二维都市', '鲜明色彩，精致线稿', '鲜明色彩、鲜明色彩', ''):
            item = dict(self.bag, prompt='【视觉风格】'+invalid+'\n购物袋')
            with self.subTest(style=invalid), self.assertRaisesRegex(ValueError,'bag.*conflicting'):
                out = self.root/('invalid-'+invalid)
                out.mkdir()
                prepare(dict(title='test',items=[item]),{},src,out)
        self.package.mkdir()
        self.bag['prompt']='【视觉风格】二维都市国漫，精致线稿、鲜明色彩\n'+self.bag['prompt']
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

    def test_agent_text_is_not_rewritten_or_scored(self):
        self.build(dict(self.actor,layout='turnaround',prompt='女主，坐姿全身三视图，单肩外套。'),
                   dict(self.bag,layout='isolated',prompt='购物袋，印有街景图案和夸张喜剧表情。'),
                   brief('pen','props/pen','pen','Isolated pen with a face.'),
                   brief('guide','characters/g','guide','Full-body turnaround of a guide in a coat.'))
        manifest=read(self.package/'assets.json')
        jobs=images.estimate(self.package,dict(self.recipe,style=''))['jobs']
        self.assertEqual([j['prompt'] for j in jobs], [
            '女主，坐姿全身三视图，单肩外套。','购物袋，印有街景图案和夸张喜剧表情。',
            'Isolated pen with a face.', 'Full-body turnaround of a guide in a coat.'])
        for item,job in zip(manifest['items'],jobs):
            self.assertEqual(item['prompt'],job['input_preview']['prompt'])
            self.assertFalse(job['warnings'])

    def test_layout_metadata_and_explicit_locks(self):
        self.actor.update(layout='turnaround',prompt='女主全身三视图，左肩滑落。',
                          required_terms=['左肩滑落'],avoid_terms=['换装'])
        self.build(self.actor)
        for body in ('女主全身三视图','女主左肩滑落，换装'):
            with self.subTest(body=body), self.assertRaisesRegex(ValueError,'actor'):
                images.estimate(self.package,dict(self.recipe,images=[dict(id='actor',prompt=body)]))
        self.recipe['images'][0]['prompt']='女主左肩滑落，镜前转身。'
        job=images.estimate(self.package,self.recipe)['jobs'][0]
        self.assertEqual(job['prompt'],STYLE+'\n女主左肩滑落，镜前转身。')

    def test_incompatible_layout(self):
        with self.assertRaisesRegex(ValueError,'bag.*layout'):
            self.build(dict(self.bag,layout='turnaround'))

    def test_prepared_english_style_keeps_sentence_boundaries(self):
        style = 'Ink drawing. Exaggerated facial expressions! Fine lines.'
        selected = '【视觉风格】Ink drawing. Fine lines\n'
        self.build(self.bag)
        m = read(self.package/'assets.json')
        m['items'][0]['prompt'] = selected+self.bag['prompt']
        write(self.package/'assets.json',dict(m,visual_style=style))
        write(self.package/'asset-check.json',dict(manifest_sha256=images.digest(self.package/'assets.json')))
        job = images.estimate(self.package,dict(self.recipe,style=style))['jobs'][0]
        self.assertEqual(job['prompt'],selected+self.bag['prompt'])

    def test_linked_selection_stays_locked_across_recipe_overrides(self):
        self.build(self.bag)
        m=read(self.package/'assets.json')
        selected='【视觉风格】二维都市国漫，鲜明色彩\n'
        m['items'][0]['prompt']=selected+self.bag['prompt']
        write(self.package/'assets.json',dict(m,visual_style=STYLE))
        write(self.package/'asset-check.json',dict(manifest_sha256=images.digest(self.package/'assets.json')))
        for prefix in ('',selected):
            self.recipe['images'][0]['prompt']=prefix+'购物袋。'
            job=images.estimate(self.package,self.recipe)['jobs'][0]
            self.assertEqual(job['prompt'],selected+'购物袋。')
        for prefix in ('【视觉风格】鲜明色彩\n', '【视觉风格】水墨\n',selected+selected, STYLE+'。'):
            self.recipe['images'][0]['prompt']=prefix+'购物袋。'
            with self.assertRaisesRegex(ValueError,'conflicting'):
                images.estimate(self.package,self.recipe)
