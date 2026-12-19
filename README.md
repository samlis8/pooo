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
