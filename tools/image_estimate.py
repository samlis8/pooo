"""Static, offline image production quote and copyable prompts."""
from decimal import Decimal
from html import escape

if __package__:
    from .asset_prompt import LABELS
else:
    from asset_prompt import LABELS


def render(q):
    title = escape(q['title'])
    jobs = q['jobs']
    unit, symbol = ('cny', '¥') if 'total_cny' in q else ('usd', 'US$')
    names = {**q['available'], **{j['id']:j['title'] for j in jobs}}
    parts = [f'''<!doctype html><html lang="zh-CN"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{title} · 制图预算</title>
<style>
*{{box-sizing:border-box}}body{{margin:0;background:#f6f4ec;color:#183b36;font:16px/1.7 system-ui,sans-serif}}
main,header>div{{width:min(1010px,92%);margin:auto}}header{{background:#113d36;color:white;padding:36px 0}}
h1,h2,h3,p{{margin:0 0 .5em}}header a{{color:#ffda9c}}header strong{{color:#ffda9c;font-size:1.55em}}
h2{{margin-top:1.6em}}article{{padding:22px;margin:16px 0;background:white;border-radius:13px}}
small{{color:#855c25}}button{{border:none;border-radius:6px;padding:9px 14px;background:#14554a;color:white;cursor:pointer}}
pre{{white-space:pre-wrap;overflow-wrap:anywhere;background:#f3f6f2;padding:16px;font:inherit}}
a{{color:#175b51}}footer{{padding:2em 0}}summary{{cursor:pointer}}nav a{{display:inline-block;margin:4px 16px 4px 0}}
</style><header><div>POOO　/　ASSETS　 ·　仅预览，未提交<h1>{title}</h1>
<strong>{len(jobs)} 张　·　预计 {symbol}{q['total_'+unit]}</strong>
<p>每项一张，按成功出图单价估算。重做、其他服务及税费未计入。实际费用以供应商结算为准。</p>''']
    for profile in q['profiles'].values():
        parts.append(f'<a href="{escape(profile["source"])}">{escape(profile["model"])}</a>　'
                     f'{symbol}{escape(profile["price_"+unit])} / 张　')
    parts.append('</div></header><main><nav>')
    for j in jobs:
        parts.append(f'<a href="#{escape(j["id"])}">{escape(j["title"])}</a>')
    parts.append('</nav><p>有参考图的任务须先确认输入图片。带“待制作”的依赖需先出图并审核，再重新报价。</p>')
    if q['inputs']:
        parts.append('<h2>待确认的上传副本</h2><p>点击查看实际输入。大图等比转为 JPEG，原始文件保持不变。</p>')
        for key, info in q['inputs'].items():
            path = escape(info['file'])
            parts.append(f'<a href="{path}" style="display:inline-block;margin:8px"><img style="width:120px;height:160px;object-fit:contain;display:block" src="{path}" alt="{escape(key)}">{escape(names[key])} · {info["bytes"]//1024} KiB</a>')
    for phase, label in enumerate(('可从文字起稿','引用已有候选图','先补前置图片')):
        batch = [j for j in jobs if (2 if j['pending'] else int(bool(j['refs'])))==phase]
        if not batch:
            continue
        subtotal = sum(Decimal(j[unit]) for j in batch)
        parts.append(f'<h2>{label} · {len(batch)} 张 · {symbol}{subtotal}</h2>')
        for j in batch:
            refs = '　'.join(f'图{n} {escape(names[k])}（{"待制作" if k in j["pending"] else "待确认"}）'
                           for n,k in enumerate(j['refs'],1)) or '纯文字'
            warnings = ''.join(f'<p><strong>需复核</strong>　{escape(w)}</p>' for w in j['warnings'])
            parts.append(f'''<article id="{escape(j['id'])}"><small>{escape(j['profile'])}　·　{escape(j['ratio'])}　·　{symbol}{j[unit]}</small>
<h3>{LABELS[j['kind']]}　·　{escape(j['title'])}</h3>{warnings}<p>{escape(j['usage'])}</p><b>{refs}</b>
<pre>{escape(j['prompt'])}</pre><button onclick="copyPrompt(this)">复制完整提示词</button>　<small>{escape(j['id'])}</small></article>''')
    if q['excluded']:
        parts.append('<p>本次未计价的缺件　'+escape('、'.join(q['excluded']))+'</p>')
    parts.append('''<footer><a href="quote.json">查看完整离线参数与报价</a></footer></main>
<script>async function copyPrompt(b){const p=b.previousElementSibling;try{await navigator.clipboard.writeText(p.textContent);b.textContent='已复制'}catch{const r=document.createRange();r.selectNodeContents(p);getSelection().removeAllRanges();getSelection().addRange(r);b.textContent='已选中，请复制'}}</script></html>''')
    return '\n'.join(parts)
