# Study Companion 全学科智能复习助手

[English](README.md) · [代数示例](examples/algebra.json) · [学科与题型](skills/study-companion/references/subjects.md)

把课件、考试范围和往年卷交给 Codex，按课程整理成精炼的 Word 讲义、可编辑的 XMind 和高清 PNG。也可以单独抽背、分析错题或批改作文。

## 安装与试用

1. 使用 Python 3.11 或更高版本。[英文说明](README.md#install)提供了 Windows、macOS 和 Linux 命令。
2. 将仓库中的 `skills/study-companion` 复制到 Codex 的技能目录，例如 `~/.codex/skills/`。安装该目录内 requirements.txt 中的依赖。
3. 开启新对话，附上课件，输入下列提示。

> $study-companion 我还有两天考高数。请按老师划定的范围提炼解题方法，保留课件页码，另外做一张思维导图。最后一道一道考我。

| 想完成的任务 | 可以这样说 |
| --- | --- |
| 英语作文 | 只反馈时态和段落衔接，不打总分。 |
| 历史论述 | 区分史料原文、作者判断和我能用来论证的依据。 |
| 材料科学基础 | 对照相图题，整理相组成和组织组成的区别。 |
| 考研衔接 | 根据目标院校大纲，标出期末已覆盖和仍需补充的内容。 |

## 数据与工具

学习记录默认保存在用户文档目录的 `StudyCompanion` 文件夹。可通过 `STUDY_HOME` 指定仓库以外的位置。每门课程分别记录，开放题可只保存分项反馈。没有真实作答时不推断掌握度。

- 从仓库根目录运行 `python skills/study-companion/scripts/publish.py examples/algebra.json output`，即可在 output 中查看示例。
- 中文导图需要支持中文的字体，可用 `STUDY_FONT` 指向本地字体文件。把示例的 language 设为 zh，并将内容改成中文，可使用中文标签。
- 扫描页、音视频转写、Word 预览需额外依赖，见[工具说明](README.md#optional-features)。录音中的专业术语和数值需要回听确认。
- 请勿在公开仓库或问题反馈中上传私人笔记、未公开试卷或学习记录。
