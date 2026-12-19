# Pooo

Pooo 是一套面向 AI 短剧制作的 Skill，覆盖剧情、分镜、导演设计和视频生成计划。四个 Skill 可以独立调用，也可以串联使用。各阶段共享 [Pooo Schema](contracts/production.schema.json)。

## 四个 Skill

| Skill | 输入 | 输出 |
| --- | --- | --- |
| [pooo-story](skills/pooo-story/SKILL.md) | 创作需求、可读取的视频或小说文本 | 人物动机、冲突、场景、动作节拍、对白和时长预算 |
| [pooo-storyboard](skills/pooo-storyboard/SKILL.md) | 剧情、项目设定 | 镜头顺序、目的、起止状态、关键帧描述和时长 |
| [pooo-direction](skills/pooo-direction/SKILL.md) | 分镜、剧情、项目设定 | 机位、景别、运镜、灯光、表演、声音和转场 |
| [pooo-generation](skills/pooo-generation/SKILL.md) | 导演方案、分镜、项目设定、模型能力配置 | 生成任务、提示词、参考图和尝试记录 |

## 快速开始

在支持 `SKILL.md` 的 Agent 中打开项目，保持 `skills/` 和 `contracts/` 的相对位置。可以直接发送以下需求。

### 串联调用

> 依次使用 pooo-story、pooo-storyboard、pooo-direction、pooo-generation。创作一段 30 秒、16:9、年代电影感的短片。1970 年代的乡村打谷场，正午女孩来到这里，角落里有个男人在等她。展示每个阶段的结果，保持人物、场景、服装和道具连续。将 project、story、storyboard、direction、generation 合并保存为 output.json，并运行校验。用 illustrative 标明未经模型验证的生成配置，预览 MiniMax H3 和 Seedance 参数，暂不提交付费接口。

### 单独调用

> 使用 pooo-story，根据这段需求创作剧情，时长 30 秒。需求是一个女孩雨夜走进废弃车站，发现一个男人正在等她。

> 使用 pooo-storyboard，根据上一步剧情重新设计分镜。画幅 9:16，总时长按叙事节奏决定。

> 使用 pooo-direction，根据上一步分镜和项目设定，输出每个镜头的导演方案。

> 使用 pooo-generation，根据导演方案和分镜规划生成任务，保持角色与场景连续。预览 MiniMax H3 和 Seedance 参数，不提交接口。

单独调用时，请提供上一步的 JSON 和项目设定。提取已有视频剧情时，Agent 需要能够读取视频。无法读取时可以提供逐字稿或场景描述，未观察到的时间码不得编造。

## 从小说改编剧情

`pooo-story` 支持自然语言创作、视频提取和小说改编。小说改编默认使用 `faithful`，保留核心事件、因果关系和人物关系，将心理活动转成可表演的动作或对白。明确允许调整事件顺序、对白或增加情节时，使用 `adaptation`。

> 使用 pooo-story 将提供的小说第一章改编为 60 秒短剧剧情。使用 faithful 模式，保留核心情节和人物关系，压缩环境描写，将心理活动外化。标注每个节拍对应的章节和段落，输出剧情 JSON。

> 使用 pooo-story 的 adaptation 模式改编所附章节。允许为短剧节奏调整事件顺序和增加衔接情节，标明新增内容，输出剧情 JSON。

请提供小说文本或可读取的文件，并说明章节范围和目标时长。长篇小说可按章节分别处理，保持人物和地点 ID 一致。后续仍使用现有的分镜、导演和生成 Skill，分镜默认采用 `creative`。

小说结果在 `story.novel_source` 记录模式及已知的标题、来源位置。每个节拍的 `novel_ref.kind` 标记 `source`（原文事件）、`adapted`（基于原文的影视化处理）或 `original`（新增事件，仅用于 adaptation）。前两类记录 `chapter`、`paragraph_start` 和 `paragraph_end`，段落从 1 开始且包含结束段。新增事件不填写原文段落。段落编号以提供的章节或片段为准。

## 分镜模式

`pooo-storyboard` 默认使用 `creative`，包括基于视频提取的剧情。镜头数量和总时长由叙事节奏决定。用户指定时长时遵循指定预算。时长变化时同步调整剧情节拍预算和目标时长。

只有明确指定 `extract` 时才还原原视频的镜头顺序和帧区间。

> 使用 pooo-story 提取这个视频的剧情，再使用 pooo-storyboard 的 extract 模式还原分镜。核对切点，记录帧区间和转场，将不确定的边界标为待核实。

还原模式需要可访问的视频文件。可用 FFmpeg 和 FFprobe 为恒定帧率视频提出切点候选。

```bash
python3 tools/inspect_video.py /path/to/video.mp4 > cuts.json
# 将视频和候选切点交给 Agent 检查，生成完整 output.json 后执行
python3 tools/validate.py output.json --require-confirmed
```

候选切点可能漏检或误检，需查看切点两侧和镜头内部。叠化等模糊边界应保留待核实标记。 `source_range` 从 0 开始，结束帧不包含在区间内。严格校验检查覆盖、时长和确认标记，无法自行确认画面中的切点。

## JSON 结构

完整项目包含五部分。

| 字段 | 内容 |
| --- | --- |
| `project` | 角色、地点、道具和参考图登记 |
| `story` | 场景、剧情节拍、对白和时长预算，小说改编时含来源信息 |
| `storyboard` | 镜头、关联节拍、起止状态和关键帧描述 |
| `direction` | 与镜头顺序对应的导演方案 |
| `generation` | 模型能力配置、生成任务和尝试记录 |

剪辑镜头和生成任务分别编号。模型支持多镜头生成时，一个任务可以包含多个连续镜头。参考图需登记实际地址，关键帧描述不会自动生成图片。

## 模型参数预览

适配器将完整 JSON 中的生成任务转换为 MiniMax H3 和 Seedance 的请求预览。默认输出两套参数，也可只选择一个模型。预览不会发送请求或读取密钥。

```bash
python3 tools/adapters.py examples/threshing.json --job job_02
python3 tools/adapters.py examples/threshing.json --job job_02 --model minimax-h3
python3 tools/adapters.py examples/threshing.json --job job_02 --model seedance
```

输出包含请求地址、请求体、查询地址模板和供执行器使用的环境变量名称。H3 使用 `MINIMAX_API_KEY`，Seedance 使用 `ARK_API_KEY`。

当前适配器要求 4–15 秒的整数时长。超出范围时需重新规划生成段。图生视频需提供已登记的 HTTP(S) 图片地址，并指定 `image_role`。

- `first_frame` 使用一张首帧图。
- `first_last_frame` 使用依次排列的首帧和尾帧图。
- `reference_image` 使用 1–9 张参考图。

H3 首尾帧模式由输入图片决定画幅，预览使用 `adaptive`。提交前需检查图片尺寸、大小和可访问性。多镜头切换时机需在成片中检查。

接口参考 [MiniMax 创建视频任务](https://platform.minimax.io/docs/api-reference/video-generation-v2-create.md) 和 [火山方舟创建视频任务](https://docs.volcengine.com/docs/ark/create-video-generation-task-api?lang=zh)。

## 示例与校验

- [打谷场示例](examples/threshing.json) 包含 8 个镜头，共 30 秒。
- [车站示例](examples/lantern.json) 展示另一段剧情的完整结构。
- [多镜头任务示例](examples/threshing-multishot.json) 展示多个镜头如何组成生成任务。
- [小说文本](examples/threshing-novel.txt)和[小说改编完整示例](examples/threshing-novel.json) 展示章节段落如何对应节拍并进入后续制作流程。

使用 Python 3.9 或更新版本，校验和参数预览无需第三方 Python 依赖。

```bash
python3 tools/validate.py examples/threshing.json
python3 tools/validate.py output.json
python3 -m unittest discover -s tests -v
```

校验器检查字段结构、引用关系、对白和场景时长、节拍覆盖与顺序、镜头和任务对应关系、配置限制及尝试记录。画面质量、表演、轴线和连续性仍需人工或视觉工具检查。

## 能力边界

Pooo 目前生成制作计划和模型请求预览。实际提交、轮询、重试执行、视频质量检查及音视频剪辑需要外部工具。首次规划时 `attempts` 为空，执行后应记录真实结果。
