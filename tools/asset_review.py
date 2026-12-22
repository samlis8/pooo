"""Render a portable, read-only asset contact sheet."""
from html import escape


def review(data):
    title = escape(data['title'])
    parts = [f'''<!doctype html><html lang="zh-CN"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1"><title>{title} · 资产审阅</title>
<style>
*{{box-sizing:border-box}}body{{margin:0;background:#f5f2ea;color:#193732;font:16px/1.65 system-ui,sans-serif}}
main,header>div{{width:min(1160px,92%);margin:auto}}header{{background:#123f38;color:white;padding:36px 0}}
h1,h2,h3,p{{margin:0 0 .55em}}h2{{margin-top:1.6em}}header a{{color:#ffe4a9;margin-right:1.3em}}
section{{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,305px),1fr));gap:18px}}
article,aside{{background:#fff;border-radius:12px;padding:18px;overflow-wrap:anywhere}}
img{{object-fit:contain;background:#16231f;height:360px;width:100%;border-radius:7px}}audio{{width:100%}}
aside{{border-left:4px solid #ba7536;margin-bottom:12px}}small,summary{{color:#775323}}summary{{cursor:pointer}}
code{{color:#5a6764}}footer{{padding:36px 0}}a{{color:#126354}}
</style><header><div>POOO　/　ASSETS　 ·　待确认<h1>{title}</h1>
<p>点击图片查看原图。候选素材尚未登记到生成任务。声音片段仅供试听，可能含现场声。</p>''']
    sections = [('candidate','image','视觉候选'),('candidate','boundary','衔接帧'),
                ('candidate','voice','原声试听'),('comparison',None,'仅作对照'),('missing',None,'待补素材')]
    groups = [(name, [i for i in data['items'] if i['status']==status and (not role or i['role']==role)])
              for status,role,name in sections]
    for name, items in groups:
        if items:
            parts.append(f'<a href="#{name}">{name} · {len(items)}</a>')
    parts.append('</div></header><main>')
    if data['joins']:
        parts.append('<h2>衔接复核</h2>')
        for note in data['joins']:
            parts.append(f'<aside>{escape(note)}</aside>')
    for name, items in groups:
        if not items:
            continue
        parts.append(f'<h2 id="{name}">{name} · {len(items)}</h2><section>')
        for item in items:
            i = {k: escape(str(v)) for k,v in item.items()}
            parts.append(f'<article><code>{i["id"]}</code><h3>{i["title"]}</h3>')
            if 'existing' in i:
                parts.append(f'<p>{i["existing"]}</p>')
            if 'file' in i:
                path = i['file']
                if i['role']=='voice':
                    parts.append(f'<audio controls preload="none" src="{path}"></audio>')
                    mark = i['interval']+' 秒'
                else:
                    parts.append(f'<a href="{path}"><img loading="lazy" src="{path}" alt="{i["title"]}"></a>')
                    mark = '帧 '+i['frame'] if 'frame' in i else ('模型生成，待确认' if 'prediction_id' in i else '原图')
                parts.append(f'<small>{i["source"]} · {mark}</small>')
            parts.append(f'<p>{i["usage"]}</p><b>保留</b>　{i["preserve"]}<br><b>可变</b>　{i["vary"]}')
            if 'prompt' in i:
                parts.append(f'<details><summary>展开制作说明</summary>{i["prompt"]}</details>')
            parts.append('</article>')
        parts.append('</section>')
    parts.append('<footer><a href="assets.json">资产清单</a>　<a href="asset-check.json">校验记录</a></footer></main></html>')
    return '\n'.join(parts)
