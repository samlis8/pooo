# Pooo

**用 AI 助手把小说、剧本或一段灵感做成短剧。** 你可以只拿分镜和提示词，也可以先试拍一段，满意后再拍其余片段，最后剪成带字幕的 MP4。

[快速开始](#快速开始) · [首次配置模型](#首次配置模型) · [选择一个 Skill](#选择一个-skill) · [从试拍到成片](#从试拍到成片) · [查看作品](#查看作品) · [看一个例子](#看一个例子) · [常见问题](#常见问题) · [开发者指南](#开发者指南)

## 快速开始

1. 在 [GitHub Releases](https://github.com/samlis8/pooo/releases) 选择最新版本，下载 **`pooo.zip`** 并解压。若暂时没有发布版本，可从仓库主页选择 **Code → Download ZIP**。用能读写本地文件、运行命令的 AI 助手（如 Codex）打开同时包含 `skills/`、`tools/` 和 `contracts/` 的文件夹。日常创作无需 Git 或 Docker。
2. 把下面这段话发给助手。第一次可以用项目自带的小说，也可以把路径换成自己的文件。
3. 看完剧情后，告诉助手要保留或调整什么。如果你没指定画风，助手会先推荐一种，等你确认后再做分镜。

```text
用 Pooo 把 examples/threshing-novel.txt 改成 30 秒竖屏短剧，保留原文结尾。
先给我看剧情和推荐画风。确认后继续做分镜、导演方案和视频提示词，暂不出图或生成视频。
```

精简包包含 6 个 Skill、工具、制作规范、示例和本说明。解压后请保留整个 `pooo/` 文件夹。需要开发或运行测试时，下载 GitHub 提供的 Source code 或克隆仓库。

如果助手没有识别 Skill，可以说「先读 skills/pooo-story/SKILL.md，再按里面的流程执行」。

| 你想做什么 | 需要准备什么 | 会调用付费媒体接口吗 |
| --- | --- | --- |
| 写剧本、做分镜、导出提示词或预览请求 | 解压后的项目和 Python 3.9 或更新版本 | 不会 |
| 生成定妆图或视频片段 | 对应服务的 API Key、计费依据和获批预算。视频下载校验需 FFprobe | 确认本批任务、素材和预算后才会 |
| 剪辑已有视频、导出字幕和质检 | 本地有声视频、FFmpeg 和 FFprobe | 不会 |

> **确认画风不会授权消费。** 图片和视频分开报价。已有视频可以直接交给剪辑 Skill，无需从编剧开始，也无需配置生成服务。

## 首次配置模型

只写剧本、整理已有素材、生成提示词或剪辑本地视频，直接跳过这一步。需要出图或拍视频时，可以先告诉助手你的选择。

```text
参考图用 Seedream 4.5，视频用 MiniMax H3。帮我保存偏好并检查配置，先不要生成。
```

1. **选模型。** 没有指定模型也没有保存过偏好时，助手会列出选项，等你选好再继续。图片和视频分别选择，也可以只为某张图换模型。
2. **填密钥。** Pooo 首次配置时会自动创建用户主目录下的 `~/.pooo/`，不需要手动建文件夹。助手会给出本地 `.env` 文件链接。打开它，在对应的等号右侧填入 API Key，其他行可以留空。请勿把密钥发到聊天里。
3. **保存后回复「已配置」。** 助手会检查是否已填写。若要验证服务商是否接受密钥，可以说「只验证图片服务鉴权，不要出图」。验证会联网读取账户或任务列表，不创建生成任务。
4. **看报价再决定。** 选好模型、填好密钥都不会自动扣费。确认本批素材、任务和预算后才会提交。结果出来后再选用满意的图片和片段。

偏好保存在 `config.json`，密钥保存在同目录的本地明文文件 `.env`，请勿分享。更新或重新下载 Pooo 时可以继续使用。要临时更换模型，可以说「这次人物用 Nano Banana，场景沿用原模型，不改默认偏好」。

## 选择一个 Skill

| 我手上有 | 使用 | 我会拿到 |
| --- | --- | --- |
| 灵感、小说、视频或现成剧本 | [pooo-story](skills/pooo-story/SKILL.md) | 剧情、对白、人物与场景设定、视觉风格提案 |
| 剧情和人物设定 | [pooo-storyboard](skills/pooo-storyboard/SKILL.md) | 逐镜时间表、镜头作用、起止动作和对白位置 |
| 已定分镜 | [pooo-direction](skills/pooo-direction/SKILL.md) | 机位、表演、光线、运镜、声音和剪辑交接 |
| 文字设定、图片或实拍片段 | [pooo-assets](skills/pooo-assets/SKILL.md) | 可复用素材、缺图提示词与报价，获批后可制作候选图 |
| 导演方案及配套分镜和设定 | [pooo-generation](skills/pooo-generation/SKILL.md) | 音画提示词、请求预览、估价、获批后试拍或批量生成、下载和重拍 |
| 已生成的片段或自备有声视频 | [pooo-editing](skills/pooo-editing/SKILL.md) | MP4、选片记录和质量报告，有定时台词时另附字幕 |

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

## 从试拍到成片

已有 Pooo 制作包时，把整个生成目录交给助手。下面每段话都可以单独复制。任务编号以你自己的清单为准。

### 1. 先给一段戏估价

```text
用 pooo-generation 从上次的制作包里选一段有对白的戏，用 MiniMax H3 估价。
列出任务编号、时长、提示词、要发给服务商的参考图、单价依据和总价。等我确认后再试拍。
```

估价按所选配置的每秒费用和片段时长计算。缺少可靠单价时，助手会先保留请求预览。**预算上限只约束本批估算，实际扣费以服务商为准。** 需要硬性限额时，先核实服务商的账户限额。

### 2. 看完试拍，再决定拍哪些片段

先听对白有没有漏词、口型能否对上，再看人物和画风是否合适。试拍满意后可以这样继续。

```text
保留试拍通过的片段，只给其余还没拍的任务报价。列出新增费用，等我确认后再批量生成并下载。
```

**中途断网或助手退出**时，保留原目录、报价和授权记录，先查原任务。查询和下载可以恢复。提交结果不明时，先到服务商后台核对任务编号，避免重复付费。

```text
用 pooo-generation 恢复上次已提交的任务，查询状态并下载完成的片段。不要提交任何新任务。
```

**只想重拍一段**时，指定生成任务编号。重拍保留原片，需要单独报价和授权。一个任务若包含多个镜头，重拍会覆盖该任务的整段内容。

```text
J02 的表演不理想。沿用原提示词，只给 J02 的第二次拍摄报价，其他片段保持不动。
```

### 3. 选片、剪辑和复核

```text
用 pooo-editing 按制作包的顺序剪成竖屏 MP4。J02 用第二次拍摄，其他段用第一版。
保留原声，附上可关闭的字幕。列出需要我看片确认的时间点。
```

只有一个版本时自动选用。重拍过的任务需要明确选哪一版。每次剪辑都写入新目录，旧版本保留。

如果你手里已经有其他工具生成的有声视频，也可以直接开始。

```text
用 pooo-editing 按文件名顺序剪辑我提供的三段有声视频。先检查画幅和时长，
用附件里的定时台词做字幕，统一响度，导出 MP4 和质量报告。
```

## 查看作品

默认每个项目保存在 `results/` 下的独立文件夹。你可以让助手「打开这次的作品目录」。创作产物保存在本地，默认不提交到 Git。

| 想查看的内容 | 在哪里找 |
| --- | --- |
| 制作方案和模型请求预览 | 生成目录中的 `output.json` 和 `preview.json`。到这一步还没有视频 |
| 每段下载的视频和任务状态 | 生成目录中的 `video-runs/任务编号/take-拍次/`，内有 `clip.mp4` 和 `state.json` |
| 剪好的视频 | 剪辑目录中的 `final.mp4` |
| 字幕 | 有定时台词时，MP4 内含可切换字幕，另存 `captions.srt` |
| 选片记录与质检结果 | 剪辑目录中的 `edit-check.json` 和 `quality.json` |

质检会标出疑似黑画面、长时间静音和对白时段缺声的位置。字幕按台本时间生成。**发布前请看片确认**台词、字幕时点、口型、角色一致性和镜头衔接，尤其要分辨刻意留白和意外黑场。

## 看一个例子

[《打谷场上的等待》原文](examples/threshing-novel.txt)里，女孩接过一封信，低头看了看，再抬头时露出惊讶。原文没有写信里是什么。怎么把这个悬念留到最后？

[这份示例制作方案](examples/threshing-novel.json)把 **30 秒拆成 8 个剪辑镜头，分 3 段交给模型**。

| 成片时间 | 镜头 | 观众看到什么 | 生成任务 |
| --- | --- | --- | --- |
| 0–11 秒 | 01–03 | 先看见空荡的打谷场。女孩走来，停下四处张望。 | 第 1 段 · 11 秒 |
| 11–22 秒 | 04–06 | 顺着女孩的视线，才看见柴垛下的男人。他起身，女孩走到他面前。 | 第 2 段 · 11 秒 |
| 22–30 秒 | 07–08 | 切到递信的手，再看女孩抬头时的表情。信的内容留在画外。 | 第 3 段 · 8 秒 |

最后一段从成片第 22 秒开始，给模型的提示词从这一段的第 0 秒算起。前 4 秒拍递信，后 4 秒拍反应。剪辑师能对上整片时间，模型也能拿到本段的动作顺序。

这个示例用于离线理解多镜头分段。当前 H3 和 Seedance 配置尚未确认单次生成多个镜头的能力，因此不能直接提交这三段示例。准备试拍时，可以让助手按单镜头任务重新编排并检查对白。

想看同一个动作怎样跨段衔接，可以对照[《末班灯》首尾帧示例](examples/lantern-flf.json)。梅的右脚刚落地，上一段结束，下一段从同一帧接着拍。

## 常见问题

**换了对话，怎么接着做？**

每个新任务默认保存在 `results/` 下的独立目录。把上次确认的阶段目录交给助手，说「沿用这个版本，继续做分镜」即可。保留整个目录，方便核对画风、时间表和确认记录。详见[结果保存规则](skills/output.md)。

**怎么让参考图和视频保持同一种画风？**

新项目确认的风格原文会写入图片和视频提示词。人物长相、衣着和场景布局还可以用参考图约束。先看候选图，选定后再复用。换了画风，旧图需要重新核对。详见[图片制作与确认](skills/pooo-assets/images.md)。

**台词会交给模型吗？**

会。说话人、原话、声线、说话时点、环境声和音效随画面一起交给支持原生音画的模型。当前流程不支持后期配音。口型、声线和动作是否自然，需要看实际生成结果。详见[原生音画说明](skills/pooo-generation/native.md)。

**要配置哪些密钥？**

只填你要用的服务。同一服务商的图片模型可以共用密钥。已有同名非空环境变量时优先使用它，修改本地文件后仍未生效可先检查密钥来源。

| 服务 | 环境变量 | 用途 |
| --- | --- | --- |
| MiniMax 国际站 | `MINIMAX_API_KEY` | MiniMax H3 视频 |
| 火山方舟（北京） | `ARK_API_KEY` | Seedance 视频 |
| [Replicate](https://replicate.com/account/api-tokens) | `REPLICATE_API_TOKEN` | Seedream 4.5 或 Nano Banana 参考图 |

模型列表取决于已安装的服务接口。自定义服务商需要先完成接口适配和验证。没有合适的模型时仍可导出提示词自行生成。

**为什么有了预览还无法试拍？**

实际生成需要通过交付检查的生成目录、原生音画方案和对应模型的计费依据。使用参考图时，还需要获准发给服务商的 HTTPS 图片地址。只有提示词或示例 JSON 时，可以让助手先补齐制作包。详见[视频执行与恢复](skills/pooo-generation/execution.md)和[图片制作与确认](skills/pooo-assets/images.md)。

## 开发者指南

剪辑需要 FFmpeg 支持 `libx264`、`aac` 和 `mov_text`，质检使用 `blackdetect` 和 `silencedetect`。可选的响度调整使用 `loudnorm`。检查视频切点和提取素材也需要 FFmpeg 与 FFprobe。

[制作包结构](contracts/production.schema.json) · [阶段交付规则](skills/workflow.md) · [固定测试集与验收标准](https://github.com/samlis8/pooo/blob/main/tests/acceptance/README.md)

<details>
<summary><strong>手动管理个人模型配置</strong></summary>

在项目根目录运行。以下命令不联网。`status` 只显示偏好、文件位置与密钥来源，`select` 自动补齐缺失的配置文件。

```bash
python3 tools/pooo_config.py status
python3 tools/pooo_config.py select image seedream-4.5
python3 tools/pooo_config.py select video minimax-h3
```

图片也可选 `nano-banana`，视频也可选 `seedance`。单独运行 `python3 tools/pooo_config.py init` 可创建空模板。macOS 和 Linux 使用目录权限 0700、文件权限 0600。Windows 使用当前用户主目录下的 `.pooo` 文件夹。

需要联网验证时运行 `python3 tools/pooo_config.py verify image` 或 `python3 tools/pooo_config.py verify video`。鉴权通过只说明该只读接口可访问，模型权限和生成质量仍需实际验证。详见[模型选择与密钥配置](skills/model-setup.md)。

</details>

<details>
<summary><strong>在本地校验示例、预览请求和运行测试</strong></summary>

在项目根目录运行。前两条命令可在精简包中执行，测试命令需要源码仓库。以下命令不会提交生成请求。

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

<details>
<summary><strong>视频估价、恢复、选片和导出</strong></summary>

以下为命令模板。在项目根目录执行，替换生成目录、任务编号、费率和输出路径。估价使用当前账户对应配置的每秒费用，币种可选 `CNY` 或 `USD`。重复 `--job` 可以选择多段，省略时包含全部任务。

```bash
# 仅估价，不联网。RATE 换成正数，BASIS 换成费率来源和日期
python3 tools/video_execute.py quote GEN quote.json --model minimax-h3 --job J01 --currency CNY --rate RATE --basis "BASIS"
```

按[执行与授权说明](skills/pooo-generation/execution.md)核对报价并取得明确授权后，才可创建对应的 `approval.json`。**会产生费用的提交命令**为 `python3 tools/video_execute.py execute GEN quote.json approval.json`。

报价绑定原生成目录。移动整个目录后仍可恢复已有任务。不要删除执行记录或复制目录重新提交。

```bash
# 只查询和下载已提交的任务，不会创建新任务
python3 tools/video_execute.py resume GEN quote.json approval.json

# 片段齐备后导出到新目录。重拍过的任务须明确选片
python3 tools/video_edit.py --generation GEN --selection selection.json NEW_CUT
```

例如 `{"J02":2}` 表示选用 J02 的第二拍。没有重拍或外部替换时可省略 `--selection selection.json`。自备有声素材可用 `--plan`，详见[剪辑说明](skills/pooo-editing/SKILL.md)。

</details>
