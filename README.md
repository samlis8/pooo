# Pooo

**给 AI 短剧创作者的 6 个 Skill。可以只做分镜和提示词，也可以试拍、生成视频、剪辑并导出 MP4。**

[快速开始](#快速开始) · [看一个例子](#看一个例子) · [选择一个 Skill](#选择一个-skill) · [常见问题](#常见问题) · [开发者指南](#开发者指南)

```text
用 Pooo 把这篇小说改成一部竖屏短剧。每一步先让我确认，暂不调用付费接口。
```

你可以先读剧情，选定画风，再逐镜看人物怎么动、台词在哪儿说、画面在哪儿切。已有剧本或分镜？直接从需要的那一步开始。

## 快速开始

1. **打开完整项目。** 下载仓库 ZIP 并解压，或打开已有的本地仓库。用能读写项目文件、执行本地命令的 AI 助手（如 Codex）打开包含 `skills/`、`tools/` 和 `contracts/` 的根目录。
2. **选一段素材。** 可以附上自己的文件，也可以直接复制下面这句话，试用仓库自带的小说。
3. **先看剧情。** 指定了画风，Pooo 就沿用。没指定时，助手会结合剧情推荐一种，等你确认再做分镜。

```text
用 pooo-story 把 examples/threshing-novel.txt 改成 30 秒短剧，保留原文结尾，先给我看剧情和推荐画风。
```

如果助手没有识别 Skill，可以说「先读 `skills/pooo-story/SKILL.md`，再按里面的流程执行」。本地文件校验需要 Python 3.9 或更新版本。检查视频切点、提取素材或处理生成图片时还需要 FFmpeg 和 FFprobe。

> **费用由你决定。** 看剧情、分镜、图片报价和视频请求预览都不会提交媒体生成任务。实际出图前需确认预算和要上传的参考图。视频默认只预览。选定模型、任务、参考图和预算后，可授权生成。剪辑已有素材无需 API Key。

## 看一个例子

[《打谷场上的等待》原文](examples/threshing-novel.txt)里，女孩接过一封信，低头看了看，再抬头时露出惊讶。原文没有写信里是什么。怎么把这个悬念留到最后？

[这份示例制作方案](examples/threshing-novel.json)把 **30 秒拆成 8 个剪辑镜头，分 3 段交给模型**。

| 成片时间 | 镜头 | 观众看到什么 | 生成任务 |
| --- | --- | --- | --- |
| 0–11 秒 | 01–03 | 先看见空荡的打谷场。女孩走来，停下四处张望。 | 第 1 段 · 11 秒 |
| 11–22 秒 | 04–06 | 顺着女孩的视线，才看见柴垛下的男人。他起身，女孩走到他面前。 | 第 2 段 · 11 秒 |
| 22–30 秒 | 07–08 | 切到递信的手，再看女孩抬头时的表情。信的内容留在画外。 | 第 3 段 · 8 秒 |

最后一段从成片第 22 秒开始，给模型的提示词从这一段的第 0 秒算起。前 4 秒拍递信，后 4 秒拍反应。剪辑师能对上整片时间，模型也能拿到本段的动作顺序。

这个示例采用多镜头配置。实际分几段取决于动作、剪辑点和模型能力。想看同一个动作怎样跨段衔接，可以对照[《末班灯》首尾帧示例](examples/lantern-flf.json)。梅的右脚刚落地，上一段结束，下一段从同一帧接着拍。

## 选择一个 Skill

| 我手上有 | 使用 | 我会拿到 |
| --- | --- | --- |
| 灵感、小说、视频或现成剧本 | [pooo-story](skills/pooo-story/SKILL.md) | 剧情、对白、人物与场景设定、视觉风格提案 |
| 剧情和人物设定 | [pooo-storyboard](skills/pooo-storyboard/SKILL.md) | 逐镜时间表、镜头作用、起止动作和对白位置 |
| 已定分镜 | [pooo-direction](skills/pooo-direction/SKILL.md) | 机位、表演、光线、运镜、声音和剪辑交接 |
| 文字设定、图片或实拍片段 | [pooo-assets](skills/pooo-assets/SKILL.md) | 可复用素材、缺图提示词与报价，获批后可制作候选图 |
| 导演方案及配套分镜和设定 | [pooo-generation](skills/pooo-generation/SKILL.md) | 音画提示词、请求预览、估价、获批后试拍或批量生成、下载和重拍 |
| 已生成的片段或自备有声视频 | [pooo-editing](skills/pooo-editing/SKILL.md) | MP4、可切换字幕、选片记录和质量报告 |

走完整流程时，按表格顺序即可。**资产准备是可选步骤**，也可以单独用来做人物定妆、场景、道具或关键帧。已有其他工具的产出，可以直接交给助手[整理外部资料](skills/external-input.md)。

### 换个起点试试

**从一句话原创**

```text
用 pooo-story 写一部悬疑短剧。女孩在末班车的车窗里看到了明天的自己。用手绘水彩风格。
```

**从视频提取剧情**

```text
用 pooo-story 提取附件视频的剧情，按原片顺序整理。听不清的台词标出来。
```

**只做参考图准备**

```text
用 pooo-assets 从这段视频里选出主角和车站的参考图。缺的图先给我提示词和预算，不上传、不出图。
```

**接着做视频提示词**

```text
用 pooo-generation 接着已确认的导演方案做。把台词和声音写进每段提示词，预览两个模型的请求参数。
```

**先试拍一段，再决定是否批量生成**

```text
用 pooo-generation 从上次的制作包里选一段有对白的戏，用 H3 估价。告诉我会发送哪些素材，等我确认后再试拍。
```

**从中断处继续，或只重拍一段**

```text
继续查询上次的视频任务并下载结果，不要新建任务。
第 2 段人物变了。只给这段重新报价，保留第一版。
```

**剪辑和质检**

```text
用 pooo-editing 按分镜顺序剪成 MP4，J02 选第二次拍摄，保留原声，带可关闭的字幕。列出需要我看片确认的位置。
```

导出时使用 FFmpeg 和 FFprobe，需要支持 libx264、AAC 和 mov_text。字幕来自台本时点。工具会检查黑画面和静音，仍需看片核实台词、口型与角色连续性。

## 常见问题

**换了对话，怎么接着做？**

每个新任务默认保存在 `results/` 下的独立目录。把上次确认的阶段目录交给助手，说「沿用这个版本，继续做分镜」即可。保留整个目录，方便核对画风、时间表和确认记录。详见[结果保存规则](skills/output.md)。

**怎么让参考图和视频保持同一种画风？**

新项目确认的风格原文会写入图片和视频提示词。人物长相、衣着和场景布局还可以用参考图约束。先看候选图，选定后再复用。换了画风，旧图需要重新核对。详见[图片制作与确认](skills/pooo-assets/images.md)。

**台词会交给模型吗？**

会。说话人、原话、声线、说话时点、环境声和音效随画面一起交给支持原生音画的模型。当前流程不支持后期配音。口型、声线和动作是否自然，需要看实际生成结果。详见[原生音画说明](skills/pooo-generation/native.md)。

**实际生成需要什么？**

准备交付检查通过的生成目录和对应服务的 API Key。MiniMax 国际站使用环境变量 `MINIMAX_API_KEY`，火山方舟使用 `ARK_API_KEY`。按账户实际计费规则换算每秒估价，提供依据和日期。费用上限只校验本次估算，实际扣费由服务商决定。没有可靠单价时保留免费预览。

每个任务的拍次和远端编号保存在生成目录的 `video-runs/` 下，换对话请保留整个目录。网络中断先恢复原任务，重拍需要重新授权。详见[付费执行与恢复命令](skills/pooo-generation/execution.md)和[剪辑用法](skills/pooo-editing/SKILL.md)。

**可以换模型吗？**

可以。目前有 MiniMax H3 和 Seedance 的[视频模型配置](tools/model_profiles.json)，以及通过 Replicate 调用 Seedream 4.5 和 Nano Banana 的[图片配置](tools/image_profiles.json)。同一协议可扩展配置，新的调用协议需要适配器。离线预览中的能力警告需要在实际提交前核实。

## 开发者指南

[制作包结构](contracts/production.schema.json) · [阶段交付规则](skills/workflow.md) · [固定测试集与验收标准](tests/acceptance/README.md)

<details>
<summary><strong>在本地校验示例、预览请求和运行测试</strong></summary>

在项目根目录运行。以下命令不会提交生成请求。

```bash
python3 tools/validate.py examples/threshing-novel.json
python3 tools/adapters.py examples/threshing-novel.json --job segment_01
python3 -m unittest discover -s tests
```

预览单个模型可追加 `--model minimax-h3` 或 `--model seedance`。示例用于理解数据结构和分段，首尾帧示例里的图片地址是占位符。正式交付使用下方的阶段检查程序。

</details>

<details>
<summary><strong>逐阶段交付与风格确认</strong></summary>

以下是命令模板。将草稿目录换成实际路径，每次使用新的输出目录。草稿只放当前阶段新增的文件，创作分镜还需提供 `scratch/plan.json`。

```bash
# 未指定画风时，先交付推荐稿并停下
python3 tools/deliver.py story draft-story pending --style recommend

# 用户确认原提案后再执行
python3 tools/deliver.py story pending ready-story --style confirm
```

用户已明确指定画风时，直接运行 `python3 tools/deliver.py story draft-story ready-story --style specified`。后续使用确认过的目录。

```bash
python3 tools/deliver.py storyboard draft-board ready-board --locked ready-story
python3 tools/deliver.py direction draft-direction ready-direction --locked ready-board
python3 tools/deliver.py generation draft-generation ready-generation --locked ready-direction --preview
```

每一步检查 `delivery-check.json`。只有 `ready` 可以交接。遇到 `pending_style` 等待风格确认，遇到 `blocked` 查看 `checks`。如已[登记参考图](skills/pooo-assets/manifest.md)，生成阶段使用登记后的导演副本。

最终的 `output.json` 包含项目、剧情、分镜、导演和生成任务。模型请求见 `preview.json`，原生音画的逐句时点见 `native-track.json`。

</details>
