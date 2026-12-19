# Pooo 2.0

面向 AI 短剧制作的四个 Skill。每个 Skill 都可以单独调用，也可以串联使用。共享契约位于 [production.schema.json](contracts/production.schema.json)。

| Skill | 输入 | 输出 |
| --- | --- | --- |
| [pooo-story](skills/pooo-story/SKILL.md) | 创作需求或可读取的视频 | 冲突、人物动机、场景、动作节拍、对白与时长预算 |
| [pooo-storyboard](skills/pooo-storyboard/SKILL.md) | 剧情、项目设定 | 镜头目的、节拍关联、起止状态、关键帧描述、时长 |
| [pooo-direction](skills/pooo-direction/SKILL.md) | 分镜、剧情、项目设定 | 调度、摄影、表演、灯光、声音和转场 |
| [pooo-generation](skills/pooo-generation/SKILL.md) | 导演方案、分镜、项目设定和生成能力配置 | 单镜头或多镜头生成任务及尝试记录 |

项目设定统一保存角色、地点、道具描述和参考图位置。剪辑镜头与生成任务分别编号。一个生成任务可以包含多个连续镜头，前提是所选模型支持。

## 使用

在支持 `SKILL.md` 的 Agent 中打开本项目，保留 `skills/` 和 `contracts/` 的相对位置。可以直接发送

> 依次使用 pooo-story、pooo-storyboard、pooo-direction、pooo-generation。创作一段 30 秒、16:9、年代电影感的短片。1970年代的乡村打谷场，正午女孩来到这里，角落里有个男人在等她。先输出各阶段结果，再将 project、story、storyboard、direction、generation 合并保存为 output.json，运行校验。模型尚未选定时使用标明为 illustrative 的单镜头配置。

已有参考视频的提取需要 Agent 能读取视频。无法读取时可提供逐字稿或场景描述。未直接观察到的时间码不得编造。

## 示例与校验

[打谷场完整示例](examples/threshing.json) 包含 8 个镜头，共 30 秒。示例中的生成配置仅用于展示结构，未对应经过验证的视频服务规格。[车站示例](examples/lantern.json) 也使用 2.0 格式。

需要 Python 3.9 或更新版本，无第三方依赖。

```bash
python3 tools/validate.py examples/threshing.json
python3 tools/validate.py output.json
python3 -m unittest discover -s tests -v
```

校验器检查本项目使用的 Schema 关键字，以及角色和地点引用、对白预算、节拍覆盖与顺序、场景时长、镜头和任务对应、配置限制、参考图登记、道具引用与尝试记录。参考图登记检查不验证文件或远程地址实际可用。它无法判断实际画面、表演、轴线或故事质量。起止状态和关键帧目前以文字描述，需人工或视觉工具检查连续性。

## 2.0 迁移

2.0 是不兼容的契约升级。旧版 JSON 需补齐人物动机与冲突、节拍和镜头状态、导演调度与声音等字段。旧版每镜头一个任务的 `shot_id` 改为任务的 `shot_ids` 数组，另需生成能力配置及尝试记录。可参考两个示例重建并校验。

## 生成边界

当前提供生成计划与记录格式，尚未接入视频模型。实际提交、轮询、重试执行、视频质量检查和音视频剪辑需要外部工具。重试记录应反映真实结果；首次计划的 `attempts` 为空。多镜头提示词及切点仍需针对具体模型适配。参考图和关键帧描述不会自动生成图片。

## 模型参数适配

默认提供 MiniMax H3 官方 V2 和火山方舟 Seedance 2.0 两个适配器。适配器只生成请求预览，不发送网络请求，也不读取密钥。

```bash
# 默认预览两个模型
python3 tools/adapters.py examples/threshing.json --job job_02

# 只预览一个模型
python3 tools/adapters.py examples/threshing.json --job job_02 --model minimax-h3
python3 tools/adapters.py examples/threshing.json --job job_02 --model seedance
```

输出包含请求地址、JSON 请求体、查询地址模板及环境变量名称。H3 使用 `MiniMax-H3`、768P，密钥变量名为 `MINIMAX_API_KEY`。Seedance 使用 `doubao-seedance-2-0-260128`、720p，密钥变量名为 `ARK_API_KEY`。这些变量名仅供后续执行器使用。

两个默认配置均接受 4–15 秒整数时长。短于 4 秒的示例镜头需重新规划生成段或在剪辑时裁切，适配器不会自动修改时长。图生视频需在任务中提供已登记的 HTTP(S) 参考图地址，并明确 `image_role`。

- `first_frame` 对应一张首帧图
- `first_last_frame` 对应依次排列的首帧和尾帧
- `reference_image` 对应 1–9 张参考图

H3 首尾帧模式的画幅由输入图决定，预览使用 `adaptive`。参考图的实际尺寸、文件大小、可访问性和内容需要在提交前检查。多镜头切点仍需成片验收。

官方文档 [MiniMax 创建视频任务](https://platform.minimax.io/docs/api-reference/video-generation-v2-create.md)、[火山方舟创建视频任务](https://docs.volcengine.com/docs/ark/create-video-generation-task-api?lang=zh)。

## 分镜模式

`pooo-storyboard` 默认使用 `creative`，包括基于视频提取的剧情。只有明确指定 `extract` 模式时才使用还原模式。旧 JSON 未填写模式时按 creative 处理。

**还原模式** 保留原视频镜头顺序和帧区间。需要可访问的视频文件，FFmpeg 和 FFprobe 可用于提出切点候选。候选可能漏检或误检，需要检查切点两侧及镜头内部。叠化等模糊边界应标记待核实。辅助工具目前仅支持恒定帧率视频，遇到可变帧率会报错。

```bash
python3 tools/inspect_video.py /path/to/video.mp4 > cuts.json
# 将视频和候选切点交给 Agent 检查，生成完整 output.json 后执行
python3 tools/validate.py output.json --require-confirmed
```

`storyboard.source_video` 保存视频位置、帧率分子分母和总帧数。每个镜头的 `source_range` 使用从 0 开始的帧号，结束帧不包含在区间内。校验检查连续覆盖、帧数对应时长及确认标记。确认标记由检查者填写，校验器无法自行证明切点正确。

**创作模式** 默认根据叙事节奏调整镜头数量、单镜头时长和总时长。原视频时长仅供参考。明确指定总时长或要求保持原时长时才固定预算。总时长变化时同步更新剧情节拍预算与目标时长，输出 `storyboard.mode = creative`。

调用示例

> 使用 pooo-story 提取这个视频的剧情，再使用 pooo-storyboard 的 extract 模式还原分镜。逐个核对原视频切点，记录帧区间和转场；不确定的标记待核实。保存完整 JSON 并运行严格校验。

> 使用 pooo-storyboard 的 creative 模式，根据上一步剧情重新设计分镜。画幅 9:16，总时长按叙事节奏决定。

> 如需固定时长，补充要求总时长 30 秒。
