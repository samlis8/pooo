# Pooo

**简体中文** · [English](README.en.md)

**用 AI 助手把小说、剧本或一段灵感做成短剧。** 你可以只拿分镜和提示词，也可以先试拍一段，满意后再拍其余片段，最后剪成 MP4。有定时台词时，还能附上可切换的字幕。

[快速开始](#快速开始) · [制作流程](#制作流程) · [选择一个 Skill](#选择一个-skill) · [资产规划](#参考资产规划与确认) · [首次配置模型](#首次配置模型) · [从试拍到成片](#从试拍到成片) · [查看作品](#查看作品) · [示例](#看一个例子) · [常见问题](#常见问题) · [开发者指南](#开发者指南)

## 快速开始

### 一句话安装

将以下指令发送给任意支持联网和本地命令执行的 AI 智能体，即可安装完整的 Pooo 系列 Skills。

```text
帮我安装 https://github.com/samlis8/pooo 的全部 6 个 Skill，按 README 运行 install.py 并检查安装结果。
```

助手会从 GitHub 的 `main` 分支获取整套文件。安装需要 Python 3.9 或更高版本。脚本会检查 FFmpeg 和 FFprobe，缺少它们仍能写剧本、做分镜和预览提示词。安装不需要 API Key，不会调用生成服务。

安装完成后，在自己的创作文件夹打开新对话。作品默认保存在该文件夹的 `results/` 下。如果智能体没有自动识别 Pooo，可以在第一次创作前发给它这条指令。

```text
请先读取 ~/.agents/skills/pooo/skills/pooo-story/SKILL.md，再按其中的流程处理我接下来的创作需求。
```

### 更新与手动安装

```text
帮我从 https://github.com/samlis8/pooo 的 main 分支更新全部 Pooo Skills，运行 install.py，保留我的作品和模型配置。
```

<details>
<summary><strong>给安装助手的步骤，以及手动安装、更新方法</strong></summary>

从 [main 下载 ZIP](https://github.com/samlis8/pooo/archive/refs/heads/main.zip)，解压后在包含 `install.py` 的目录运行 `python3 install.py`。更新时下载新 ZIP 并重复执行。Windows 可用 `py -3 install.py`。

也可以使用 Git。首次安装请在空闲位置克隆，助手可用临时目录。不要只复制六个 Skill 子目录。

```bash
git clone --depth 1 --branch main https://github.com/samlis8/pooo.git
cd pooo
python3 install.py
```

如果保留了上述克隆，更新时在该目录运行以下命令。

```bash
git pull --ff-only
python3 install.py
```

脚本将六个 Skill、共享工具、制作规范和示例一起复制到 `~/.agents/skills/pooo/`。请核对退出状态、六个名称和媒体依赖提示。相同版本会显示 `unchanged`。发现已有同名独立 Skill、非本工具管理的目标目录或本地修改时，先报告冲突并保留文件。安装完成后无需保留下载目录，个人配置仍在 `~/.pooo/`。

需要固定版本时可在 [Releases](https://github.com/samlis8/pooo/releases) 下载 `pooo.zip`。旧包若没有安装脚本，可直接用助手打开解压后的项目目录，按包内说明使用。

</details>

### 试做第一部短剧

把下面这段话发给助手。也可以把示例路径换成自己的小说文件。

```text
用 Pooo 把 examples/threshing-novel.txt 改成 30 秒竖屏短剧，保留原文结尾。
先给我看剧情和推荐画风。确认后继续做分镜、导演方案、参考资产清单和视频提示词，暂不出图或生成视频。
```

确认画风后再做分镜。完成这次练习可以拿到制作方案和提示词，无需图片或视频 API Key。

## 制作流程

![Pooo 六个 Skill 的工作流程，从编剧、分镜、导演，经资产规划和视频生成，到剪辑与复核](skills/workflow.svg)

**只要提示词**可以在第 5 步预览后结束。**自备有声视频**可以直接从第 6 步开始。每个 Skill 都可以单独使用，已有资料可交给助手[整理成所需输入](skills/external-input.md)。

| 你想做什么 | 需要准备什么 | 会调用付费媒体接口吗 |
| --- | --- | --- |
| 写剧本、做分镜、导出提示词或预览请求 | 项目文件和 Python | 不会 |
| 从视频提取素材、整理本地参考图 | FFmpeg 和 FFprobe | 不会 |
| 生成参考图 | 图片服务 API Key、FFmpeg | 确认本批用图、任务和预算后才会 |
| 生成视频片段 | 视频服务 API Key、FFprobe | 单独确认本批素材、任务和预算后才会 |
| 剪辑已有视频、导出字幕和质检 | 本地有声视频、FFmpeg 和 FFprobe | 不会 |

> **确认画风不会授权消费。** 图片和视频分开报价。表中只说明媒体生成费用，AI 助手本身的费用取决于你使用的服务。

## 选择一个 Skill

| 我手上有 | 使用 | 我会拿到 |
| --- | --- | --- |
| 灵感、小说、视频或现成剧本 | [pooo-story](skills/pooo-story/SKILL.md) | 剧情、对白、人物与场景设定、视觉风格提案 |
| 剧情和人物设定 | [pooo-storyboard](skills/pooo-storyboard/SKILL.md) | 逐镜时间表、镜头作用、起止动作和对白位置 |
| 已定分镜 | [pooo-direction](skills/pooo-direction/SKILL.md) | 机位、表演、光线、运镜、声音和剪辑交接 |
| 文字设定、图片或实拍片段 | [pooo-assets](skills/pooo-assets/SKILL.md) | 资产清单、可复用素材、缺图提示词与报价，获批后可制作候选图 |
| 导演方案及配套分镜和设定 | [pooo-generation](skills/pooo-generation/SKILL.md) | 音画提示词、请求预览、估价、获批后试拍或批量生成、下载和重拍 |
| 已生成的片段或自备有声视频 | [pooo-editing](skills/pooo-editing/SKILL.md) | MP4、选片记录和质量报告，有定时台词时另附字幕 |

### 换个起点试试

**从一句话原创**

```text
用 pooo-story 写一部悬疑短剧。女孩在末班车的车窗里看到了明天的自己。用手绘水彩风格。
```

**从视频提取剧情**

```text
用 pooo-story 提取附件视频的剧情，按原片顺序整理。听不清的台词标出来。
```

只提取剧情时，助手会记录原片的样子，不会让你选画风。之后说「继续做分镜」，默认会重新设计镜头。如果还没定画风，助手会先推荐一种，等你选择。你可以直接说「沿用原片画风」或指定新画风，已经确认过的不用再选。

如果想保留原来的镜头和剪辑节奏，可以说「按原视频逐镜还原分镜」。助手会对照原视频，保留原片画风。

**从已有剧本做分镜**

```text
用 pooo-storyboard 把附件剧本拆成 30 秒竖屏分镜，二维水墨国漫，淡彩留白。
标出每个镜头的起止动作和对白时间，检查台词能不能说完。
```

**给定稿分镜补导演方案**

```text
用 pooo-direction 保留附件分镜的顺序和时长，补上机位、运镜和表演提示，检查前后镜头能否接上。
```

**只做参考图准备**

```text
用 pooo-assets 从这段视频里选出主角和车站的参考图。缺的图先给我提示词和预算，不上传、不出图。
```

**接着做视频提示词**

```text
用 pooo-generation 接着已确认的导演方案做。把台词和声音写进每段提示词，预览两个模型的请求参数。
```

## 参考资产规划与确认

从导演方案进入视频生成前，**每次都要规划参考资产，可以不生成新图**。助手会结合实际镜头，列出需要保持一致的对象、涉及的镜头、已有素材和缺图数量。你已明确选择时，助手会沿用这个决定。

![导演方案后规划资产，按需复用、生成或混合用图，也可只导出图片提示词或接受纯文字生成的风险](skills/asset-flow.svg)

跨镜头出现的主角、不同造型、反复出现的场景和关键道具，默认建议准备参考图。普通背景或独立空镜可以只用文字。指定首帧或首尾帧时，必须提供对应位置的图片。

```text
用 pooo-assets 检查这份导演方案，按镜头列出必需和建议的参考图。
优先用我已有的图片，缺的再用 AI 补。先给我看清单和预计费用，不上传、不出图。
```

只想自己出图，可以让助手「只导出参考图提示词」，流程到此结束。只想预览视频提示词或估价，也会先整理资产清单，之后无需配置密钥。决定试拍时，再确认用图方式和拍摄预算。

## 首次配置模型

只做预览或估价无需密钥。准备生成时，可以先告诉助手你的选择。

> **版本提示**　如果解压后没有 `tools/pooo_config.py`（例如 v0.1.0），请按[密钥对照表](#模型和密钥)设置助手可读取的环境变量。下方自动创建配置文件的步骤适用于包含该工具的版本。

```text
这次参考图用 Replicate 的 Qwen Image 3.0 Pro，视频用同一平台的 Seedance 2.0。
帮我检查配置，不保存模型偏好，先不要上传或生成。
```

1. **选模型。** 如果没有指定图片模型，也没有保存过偏好，纯文字生图或只用一张输入图时，Pooo 会优先推荐 [Replicate 的 Qwen Image 3.0 Pro](https://replicate.com/alibaba/qwen-image-3-pro)。你可以选其他模型，也可以只为某张图换模型。需要同时参考多张图时，助手会请你选择 Seedream 4.5 等支持多图的模型。视频可选 [Replicate 的 Seedance 2.0](https://replicate.com/bytedance/seedance-2.0)、火山方舟的 Seedance 2.0 或 MiniMax H3。选 Seedance 时请同时说明服务商。
2. **填密钥。** Pooo 首次配置时会自动创建用户主目录下的 `~/.pooo/`，不需要手动建文件夹。助手会给出本地 `.env` 文件链接。打开它，在对应的等号右侧填入 API Key，其他行可以留空。按上面的示例，只需填写一次 `REPLICATE_API_TOKEN`，图片和视频共用。请勿把密钥发到聊天里。
3. **保存后回复「已配置」。** 助手会检查是否已填写。若要验证服务商是否接受密钥，可以说「只验证图片服务鉴权，不要出图」。验证会联网读取账户、模型列表或任务列表，不创建生成任务。
4. **看报价再决定。** 选好模型、填好密钥都不会自动扣费。确认本批素材、任务和预算后才会提交。结果出来后再选用满意的图片和片段。

默认只为本次任务选模型。明确要求保存时，模型偏好写入 `config.json`。密钥保存在同目录的本地明文文件 `.env`，请勿分享。更新或重新下载 Pooo 时可以继续使用。要临时更换模型，可以说「这次人物用 Nano Banana，场景沿用原模型，不改默认偏好」。换模型后需要重新估价和授权，已提交的任务仍向原服务商查询。

### 怎样把参考图用到视频里

1. 用 `pooo-assets` 整理人物、场景、道具或关键帧。已有图片可以复用，缺图时先看提示词和报价，再决定是否出图。
2. 打开候选图页面，核对人物长相、服装、光线和动作，明确选用哪些图。**选中本地图片不会自动上传。**
3. 选好图片后，让助手[登记参考图](skills/pooo-assets/manifest.md)。Seedance 优先在本地准备图片，确认费用和发送范围后，通过 Base64 随视频请求直传。其他模型需要 HTTPS 链接时，可提供已有地址，或单独授权用 PixelVault 临时托管。持有链接的人都能看到图片，匿名上传最长保留 30 天。

## 从试拍到成片

已有 Pooo 制作包时，把整个生成目录交给助手。旧版或仅预览的制作包可以估价。开始新拍摄前，助手会确认资产方案，另存可拍摄的制作包并重新报价。下面每段话都可以单独复制。任务编号以你自己的清单为准。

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

**视频生成中断**时，保留原目录、报价和授权记录，先查原任务。查询和下载可以恢复。提交结果不明时，先到服务商后台核对任务编号，避免重复付费。

```text
用 pooo-generation 恢复上次已提交的任务，查询状态并下载完成的片段。不要提交任何新任务。
```

**图片生成中断**时，请先让助手核对本地提交记录和服务商历史。每份图片报价只能执行一批。保留成功的图片，确认缺项后再单独报价，避免重复购买。

**只想重拍一段**时，指定生成任务编号。重拍保留原片，需要单独报价和授权。一个任务若包含多个镜头，重拍会重新生成整段内容。

```text
J02 的表演不理想。沿用原提示词，只给 J02 的第二次拍摄报价，其他片段保持不动。
```

### 3. 选片、剪辑和复核

```text
用 pooo-editing 按制作包的顺序剪成竖屏 MP4。J02 用第二次拍摄，其他段用第一版。
保留原声，附上可关闭的字幕。列出需要我看片确认的时间点。
```

只有一个版本时自动选用。重拍过的任务需要明确选哪一版。每次剪辑都写入新目录，旧版本保留。

自备视频需要有音轨，画幅要与目标成片一致，时长要足够。横屏素材要先处理好构图，剪辑工具不会自动裁成竖屏。

```text
用 pooo-editing 按文件名顺序剪辑我提供的三段有声视频。先检查画幅和时长，
用附件里的定时台词做字幕，统一响度，导出 MP4 和质量报告。
```

## 查看作品

默认每个项目保存在 `results/` 下的独立文件夹。你可以让助手「打开这次的作品目录」。创作产物保存在本地，默认不提交到 Git。

| 想查看的内容 | 在哪里找 |
| --- | --- |
| 参考资产清单、选择和各段用图方式 | 新版生成目录中的 `asset-plan.json` |
| 参考素材和候选图 | 素材目录的 `index.html`，出图后查看图片报价目录的 `run/review/index.html` |
| 制作方案和模型请求预览 | 生成目录中的 `output.json` 和 `preview.json`。到这一步还没有视频 |
| 每段下载的视频和任务状态 | 生成目录中的 `video-runs/任务编号/take-拍次/`，内有 `clip.mp4` 和 `state.json` |
| 剪好的视频 | 剪辑目录中的 `final.mp4` |
| 字幕 | 有定时台词时，MP4 内含可切换字幕，另存 `captions.srt` |
| 选片记录与质检结果 | 剪辑目录中的 `edit-check.json` 和 `quality.json` |

质检会标出疑似黑画面、长时间静音和对白时段缺声的位置。字幕按台本时间生成。**发布前请看片确认**台词、字幕时点、口型、角色一致性和镜头衔接，尤其要分辨刻意留白和意外黑场。

## 看一个例子

[《打谷场上的等待》原文](examples/threshing-novel.txt)里，女孩接过一封信，低头看了看，再抬头时露出惊讶。原文没有写信里是什么。怎么把这个悬念留到最后？

[这份示例制作方案](examples/threshing-novel.json)采用 **16:9 横屏**，把 30 秒拆成 8 个剪辑镜头，再编成 3 个生成任务。快速开始里的竖屏练习使用同一篇原文，构图和分镜可以不同。

| 成片时间 | 镜头 | 观众看到什么 | 生成任务 |
| --- | --- | --- | --- |
| 0–11 秒 | 01–03 | 先看见空荡的打谷场。女孩走来，停下四处张望。 | 第 1 段 · 11 秒 |
| 11–22 秒 | 04–06 | 顺着女孩的视线，才看见柴垛下的男人。他起身，女孩走到他面前。 | 第 2 段 · 11 秒 |
| 22–30 秒 | 07–08 | 切到递信的手，再看女孩抬头时的表情。信的内容留在画外。 | 第 3 段 · 8 秒 |

最后一段从成片第 22 秒开始，给模型的提示词从这一段的第 0 秒算起。前 4 秒拍递信，后 4 秒拍反应。剪辑师能对上整片时间，模型也能拿到本段的动作顺序。

这个示例用于离线理解多镜头分段。当前 H3 和 Seedance 配置尚未确认单次生成多个镜头的能力，因此不能直接提交这三段示例。准备试拍时，可以让助手按单镜头任务重新编排并检查对白。

想看同一个动作怎样跨段衔接，可以对照[《末班灯》首尾帧示例](examples/lantern-flf.json)。梅的右脚刚落地，上一段结束，下一段从同一帧接着拍。

## 常见问题

### 换了对话，怎么接着做？

每个新任务默认保存在 `results/` 下的独立目录。把上次确认的阶段目录交给助手，说「沿用这个版本，继续做分镜」即可。保留整个目录，方便核对画风、时间表和确认记录。详见[结果保存规则](skills/output.md)。

### 怎么让参考图和视频保持同一种画风？

视频沿用确认的画风原文。智能体按[五类用途](skills/pooo-assets/prompts.md)选择适用的画风描述、设计构图并写完整提示词。程序核对画风标记、主体、必需词和禁用词。报价时可查看实际将发送的提示词。人物长相、衣着和场景布局还可以用参考图约束。先看候选图，选定后再复用。换了画风，旧图需要重新核对。详见[图片制作与确认](skills/pooo-assets/images.md)。

### 台词会交给模型吗？

会。说话人、原话、声线、说话时点、环境声和音效随画面一起交给支持原生音画的模型。当前流程不支持后期配音。口型、声线和动作是否自然，需要看实际生成结果。详见[原生音画说明](skills/pooo-generation/native.md)。

### 模型和密钥

只填你要用的服务。Replicate 的图片与视频模型共用一个密钥。已有同名非空环境变量时优先使用它，修改本地文件后仍未生效可先检查密钥来源。

| 服务 | 环境变量 | 用途 |
| --- | --- | --- |
| MiniMax 国际站 | `MINIMAX_API_KEY` | MiniMax H3 视频 |
| 火山方舟（北京） | `ARK_API_KEY` | Seedance 视频 |
| [Replicate](https://replicate.com/account/api-tokens) | `REPLICATE_API_TOKEN` | Qwen Image 3.0 Pro、Seedream 4.5、Nano Banana、Qwen Image 2 / 2 Pro 参考图，以及 Seedance 2.0 视频 |
| [阿里云百炼，北京地域](https://help.aliyun.com/zh/model-studio/get-api-key) | `DASHSCOPE_API_KEY` | Qwen-Image 2.1 Turbo / Pro |

模型列表取决于已安装的服务接口。自定义服务商需要先完成接口适配和验证。没有合适的模型时仍可导出提示词自行生成。

### 为什么有了预览还无法试拍？

实际生成需要通过交付检查的生成目录、原生音画方案和对应模型的计费依据。生成前请核对将发送给服务商的图片和传输方式。切换到公开图床时，助手会先询问上传授权，再重新报价。只有提示词或示例 JSON 时，可以让助手先补齐制作包。详见[视频执行与恢复](skills/pooo-generation/execution.md)和[图片制作与确认](skills/pooo-assets/images.md)。

## 开发者指南

下文的项目根目录指含有 `tools/` 的 Pooo 目录。运行测试请使用完整源码，安装目录和 Release 精简包不含测试目录。

剪辑需要 FFmpeg 支持 `libx264`、`aac` 和 `mov_text`，质检使用 `blackdetect` 和 `silencedetect`。可选的响度调整使用 `loudnorm`。检查视频切点和提取素材也需要 FFmpeg 与 FFprobe。

[制作包结构](contracts/production.schema.json) · [阶段交付规则](skills/workflow.md) · [固定测试集与验收标准](https://github.com/samlis8/pooo/blob/main/tests/acceptance/README.md)

<details>
<summary><strong>手动管理个人模型配置</strong></summary>

在项目根目录运行。以下命令不联网。`status` 只显示偏好、文件位置与密钥来源，`init` 补齐空模板，最后一行用示例离线预览请求。若要保存长期偏好，可另行运行 `python3 tools/pooo_config.py select video replicate-seedance-2.0`。

```bash
python3 tools/pooo_config.py status
python3 tools/pooo_config.py init
python3 tools/adapters.py examples/lantern-flf.json --model replicate-seedance-2.0 --job job_01
```

图片也可选 `seedream-4.5`、`nano-banana`、`qwen-image-2`、`qwen-image-2-pro`、`qwen-image-2.1-turbo` 或 `qwen-image-2.1-pro`。百炼按人民币报价，Replicate 按美元报价，跨币种需分批确认。视频可选 `replicate-seedance-2.0`（Replicate，美元）、`seedance`（火山方舟）或 `minimax-h3`（MiniMax）。单独运行 `python3 tools/pooo_config.py init` 可创建空模板。macOS 和 Linux 使用目录权限 0700、文件权限 0600。Windows 使用当前用户主目录下的 `.pooo` 文件夹。

未保存偏好时，可以用 `python3 tools/pooo_config.py verify video --model replicate-seedance-2.0` 联网验证 Replicate 账户。已有偏好时运行 `python3 tools/pooo_config.py verify image` 或 `python3 tools/pooo_config.py verify video`。鉴权通过只说明该只读接口可访问，模型权限和生成质量仍需实际验证。详见[模型选择与密钥配置](skills/model-setup.md)。

</details>

<details>
<summary><strong>在本地校验示例、预览请求和运行测试</strong></summary>

在项目根目录运行。前两条命令可在精简包中执行，测试命令需要源码仓库。以下命令不会提交生成请求。

```bash
python3 tools/validate.py examples/threshing-novel.json
python3 tools/adapters.py examples/threshing-novel.json --job segment_01
python3 -m unittest discover -s tests
```

预览 Replicate 视频请追加 `--model replicate-seedance-2.0`。不加参数时仍预览 MiniMax H3 和火山方舟。示例用于理解数据结构和分段，首尾帧示例里的图片地址是占位符。正式交付使用下方的阶段检查程序。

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

用户已明确指定画风时，直接运行 `python3 tools/deliver.py story draft-story ready-story --style specified`。创作型分镜需要上游目录中的 `visual-style.json` 与项目画风一致且已确认。提取稿或外部剧本缺少确认记录时，保留原稿，按上述步骤另存一份已确认的剧情。

```bash
python3 tools/deliver.py storyboard draft-board ready-board --locked ready-story
python3 tools/deliver.py direction draft-direction ready-direction --locked ready-board
python3 tools/asset_plan.py ready-direction
# 仅预览和估价
python3 tools/deliver.py generation draft-generation ready-generation --locked ready-direction --assets preview --preview
```

资产清单根据场次列出可能出镜的人物，需要对照分镜核实。正式拍摄时，把 `--assets preview` 换成用户确认的 `--assets existing`（已有图）、`--assets generated`（AI 出图）、`--assets mixed`（混合）或 `--assets text-only`（接受一致性风险后纯文字生成），使用新的输出目录。`--preview` 只控制请求预览，不能代替资产选择。以上命令需要包含 `tools/asset_plan.py` 的版本。

每个交付阶段检查 `delivery-check.json`。只有 `ready` 可以交接。遇到 `pending_style` 等待风格确认，遇到 `blocked` 查看 `checks`。如已[登记参考图](skills/pooo-assets/manifest.md)，生成阶段使用登记后的导演副本。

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
