# Study Companion

[简体中文](README.zh-CN.md) · [Example plan](examples/algebra.json) · [Skill instructions](skills/study-companion/SKILL.md)

Study Companion is a Codex skill that turns course materials into editable Word study guides, XMind maps and short quizzes. It keeps evidence from past exams separate from predictions and tracks mistakes by course.

> **Try this**  
> $study-companion I have 45 minutes to review these algebra slides. Make a one-page guide and a mind map. Then ask me one question at a time. Wait for my answer before giving any hints.

## What changes with the subject?

| Course | Review focus | Practice |
| --- | --- | --- |
| Mathematics | Conditions, worked steps and counterexamples | Change a condition and check the result |
| Language learning | Context, grammar and natural phrasing | Revise a paragraph with feedback on two criteria |
| History | Primary sources, chronology and competing explanations | Defend a claim with evidence |
| Engineering | Diagrams, assumptions and units | Diagnose a calculation or interpret a graph |

The same workflow works with other courses. Ask for a single deliverable or the full set. The default pack includes a Word handout, one XMind workbook and a PNG for each map. Quizzes run in the conversation.

## Install

Use Python 3.11 or newer. Clone the repo, then copy **only the skill folder** into your Codex skills directory. If a folder with the same name already exists, compare or back it up before updating.

**Windows PowerShell**

```powershell
git clone https://github.com/JiangChenziX/study-companion.git
Set-Location study-companion
$dest = Join-Path $HOME ".codex/skills"
New-Item -ItemType Directory -Path $dest -Force | Out-Null
if (Test-Path "$dest/study-companion") { throw "Skill already exists" }
Copy-Item -Recurse skills/study-companion $dest
python -m pip install -r skills/study-companion/requirements.txt
```

**macOS or Linux**

```sh
git clone https://github.com/JiangChenziX/study-companion.git
cd study-companion
mkdir -p "$HOME/.codex/skills"
test ! -e "$HOME/.codex/skills/study-companion" && cp -R skills/study-companion "$HOME/.codex/skills/"
python3 -m pip install -r skills/study-companion/requirements.txt
```

Use a Python environment available to Codex. If you have a custom skills directory, use that instead. Start a new chat and invoke `$study-companion`. The skill follows the learner's language. The reference manuals, internal tags and record keys are in Chinese.

## Run a small example

From the repository root, use `python3` in place of `python` if needed.

```sh
python skills/study-companion/scripts/publish.py examples/algebra.json output
python -m unittest discover -s tests
```

The first command renders the provided algebra outline into a DOCX, an XMind file and a PNG. Codex writes the outline when working from your course files. The renderer alone does not summarize a lecture. Run the tests with a supported font installed. Set `STUDY_FONT` to a local TrueType or OpenType font path if automatic selection fails.

## Optional features

| Feature | Setup |
| --- | --- |
| Progress and mistake history | Run `python skills/study-companion/scripts/study.py init` once. Records use the Python standard library. |
| Scanned pages | Install `rapidocr-onnxruntime`. Verify uncommon terms, equations and diagrams against the original. |
| Local audio transcription | Install `faster-whisper` and pass an existing local model directory with `--model`. Video processing covers the audio track. |
| Word page previews | On Windows, install `pywin32` and use Microsoft Word with trusted generated documents. |

## Data and privacy

Local records and extraction caches default to `~/Documents/StudyCompanion`. Change the location with `STUDY_HOME` before running the tools. Keep it outside this repository. The scripts do not automatically sync your records or train a model. Material you give to Codex is handled by the environment where you run it.

Report issues with a minimal synthetic example, the command, operating system and observed result. Leave out personal notes, real exam papers, recordings and learning records.
