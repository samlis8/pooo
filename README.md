# Pooo

面向视频创作的 AI Skills 初版。四个独立 Skill 可以由支持 `SKILL.md` 的 AI Agent 按顺序调用，也可以单独使用。

## 创作流程

| Skill | 输入 | 输出 |
| --- | --- | --- |
| `pooo-story` | 自然语言需求或可读取的参考视频、项目设定 | 剧情与场景 |
| `pooo-storyboard` | 剧情、项目设定 | 有时长的镜头列表 |
| `pooo-direction` | 分镜、项目设定 | 景别、机位、运镜、灯光、表演和转场 |
| `pooo-generation` | 导演指令、分镜、项目设定 | 文生视频或图生视频任务 |

共享格式位于 [JSON Schema](contracts/production.schema.json)，完整示例位于 [末班灯](examples/lantern.json)。项目设定保存角色、地点、画幅和视觉风格，阶段之间通过稳定 ID 关联。

## 使用

在 AI Agent 中打开本项目，并让 Agent 读取对应目录下的 `SKILL.md`。若使用支持 Skill 安装的客户端，保留本仓库目录结构和 `contracts/`，确保 Skill 能读取共享契约。

可以直接给 Agent 以下需求

> 使用 pooo-story、pooo-storyboard、pooo-direction 和 pooo-generation，创作一段 10 秒的 16:9 写实短片。雨夜，一位旅客在旧车站发现一盏亮灯。先建立项目设定，再逐阶段生成 JSON，合并为符合 contracts/production.schema.json 的完整对象，保存为 output.json。运行校验并修复问题。

单独调用时，向对应 Skill 提供表中所需输入即可。已有视频提取需要 Agent 具备视频读取能力。无法读取时可提供逐字稿或场景描述。

## 本地校验

需要 Python 3.9 或更新版本，无第三方依赖。

```bash
python3 tools/validate.py examples/lantern.json
python3 tools/validate.py output.json
python3 -m unittest discover -s tests -v
```

校验器检查本项目使用的 Schema 约束，以及场景、角色、镜头引用、顺序、时长、画幅和图生视频参考图的一致性。它只支持本项目用到的 JSON Schema 关键字。

## 初版边界

生成 Skill 输出模型无关的任务，尚未接入视频服务，也不会产生视频文件。实际渲染需要 Agent 配备相应服务工具并处理模型支持的时长、画幅及费用。示例是预先编写的完整流程数据，可用于检查格式和阶段衔接。
