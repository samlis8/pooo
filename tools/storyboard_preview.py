"""Render the checked board and its sidecar as an offline reading copy."""
from html import escape


def render(story, board, timeline):
    scenes = {scene["id"]: scene for scene in story["scenes"]}
    beats = {b["id"]: b for scene in scenes.values() for b in scene["beats"]}
    shots = board["shots"]
    title = escape(story["title"])
    result = [f"""<!doctype html><html lang="zh-CN"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{title} · 文字分镜</title>
<style>
*{{box-sizing:border-box}}body{{margin:0;color:#223939;background:#f4f1e8;font:16px/1.65 system-ui,sans-serif}}
main,header div{{max-width:900px;padding:28px 5%;margin:auto}}header{{background:#123739;color:#fff9ed}}
h1,h2,h3,strong{{font-family:Songti SC,STSong,serif}}h1{{font-size:clamp(32px,6vw,54px);margin:12px 0}}
h2{{margin:26px 0 6px}}h3{{font-size:21px;margin:8px 0}}p{{margin:8px 0}}
header small{{color:#efc182}}small{{font:14px/1.6 monospace}}a{{color:inherit}}
nav{{position:sticky;top:0;background:#f4f1e8;padding:10px 0;display:flex;gap:3px}}
nav a{{height:24px;min-width:1px;background:#a85035}}nav a.alt{{background:#256466}}nav a:hover,nav a:focus{{background:#c99135}}
article{{scroll-margin-top:52px;background:#fffefa;border-top:3px solid #a85035;padding:20px;margin:16px 0;break-inside:avoid}}
article.alt{{border-color:#256466}}article:target{{outline:2px solid #c99135}}
aside{{display:grid;grid-template-columns:1fr 1fr;gap:10px;margin:14px 0}}
aside div{{background:#f4f3ed;padding:12px}}article small{{color:#5a645c;display:block}}
blockquote{{margin:12px 0;border-left:3px solid #cfaa6b;padding-left:12px}}
summary{{cursor:pointer}}footer{{margin-top:12px;font-size:14px}}
@media(max-width:600px){{aside{{grid-template-columns:1fr}}}}
@media print{{nav{{display:none}}main{{padding:0}}header{{background:white;color:black}}}}
</style><header id="top"><div><small>POOO　 /　 STORYBOARD</small>
<h1>{title}</h1>{len(scenes)} 场　·　{len(shots)} 镜　·　{timeline['duration_seconds']:g} 秒
</div></header><main>文字分镜 · 时间条按镜长分配，点击跳转。跨镜台词标示整句区间。<nav>"""]
    cards = []
    previous = None
    for i, (shot, row) in enumerate(zip(shots, timeline["shots"]), 1):
        scene = scenes[shot["scene_id"]]
        index = list(scenes).index(scene["id"]) + 1
        style = "alt" if index % 2 == 0 else ""
        sid = escape(shot["id"])
        result.append(f'<a class="{style}" href="#s{i}" title="{sid}" aria-label="{sid}" '
                      f'style="flex:{shot["duration_seconds"]}"></a>')
        if previous != scene["id"]:
            cards.append(f'<h2>第 {index} 场 · {escape(scene["location_id"])}</h2>{escape(scene["summary"])}')
            previous = scene["id"]
        start, end = row["start_seconds"], row["end_seconds"]
        cards.append(f'<article id="s{i}" class="{style}"><small>{sid}　 {start}–{end} s　 /　'
                     f'{shot["duration_seconds"]} s</small><h3>{escape(shot["action"])}</h3>'
                     f'<p>{escape(shot["purpose"])}</p>')
        for j, move in enumerate(row.get("moves", [])):
            cards.append(f'<small>#{j}　{move["start_seconds"]}–{move["end_seconds"]} s　'
                         f'{escape(move["action"])}</small>')
            for event in move.get("custody", []):
                cards.append(f'<small>交接　{escape(event["item"])}　{escape(event["source"])} → '
                             f'{escape(event["destination"])}</small>')
        for ref in row["dialogue_refs"]:
            line = beats[ref["beat_id"]]["dialogue"][ref["line_index"]]
            a, b = ref["start_seconds"], ref["end_seconds"]
            label = "承接上镜　" if a < start else ""
            cards.append(f'<blockquote><small>{label}{escape(line["speaker_id"])}　{a}–{b} s　'
                         f'{escape(line["tone"])}</small><strong>{escape(line["text"])}</strong></blockquote>')
            if "sync" in ref:
                cue = ref["sync"]
                label = {"during": "动作中开口", "after": "动作完成后开口", "lead": "声音先入"}[cue["relation"]]
                cards.append(f'<small>{escape(cue["shot_id"])} #{cue["move"]} · {label}　'
                             f'{escape(cue["reason"])}</small>')
        frames = {f["moment"]: escape(f["description"]) for f in shot["keyframes"]}
        cards.append(f'<aside><div><small>起幅</small>{frames["start"]}</div>'
                     f'<div><small>落幅</small>{frames["end"]}</div></aside>'
                     f'<details><summary>动作衔接</summary>{escape(shot["start_state"])} → '
                     f'{escape(shot["end_state"])}</details><footer>剪辑点　{escape(row["cut"])}'
                     '　<a href="#top">回顶部 ↑</a></footer></article>')
    return "\n".join(result + ["</nav>", *cards, "</main></html>"]) + "\n"
