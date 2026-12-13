# Run Your Own AI: track overview and local delivery plan

**Status:** DRAFT ONLY. Needs human approval. Do not post, publish, or send. The six lesson packs in this folder are English only. A Spanish version comes only after a human approves the English and then reviews a full translation.
**Draft date:** 1 Dec 2026 (America/New_York)

## What the track is

A hands-on Family Co-Learning track about running a language model on a computer your family controls. It is written for teens and parents learning together, with a kid layer for younger siblings. No cloud account is needed. It makes no claim about speed or answer quality that has not been measured.

| # | Lesson | File | Hands-on level |
|---|---|---|---|
| 1 | A model on your computer, and a chatbot on a website | `lesson-01-model-on-your-computer-vs-website.md` | Paper only |
| 2 | What fits on a home computer | `lesson-02-what-fits-on-a-home-computer.md` | Paper cards and a calculator |
| 3 | Starting a local model | `lesson-03-starting-a-local-model.md` | A few typed commands, grown-up present |
| 4 | Asking, then checking | `lesson-04-asking-then-checking.md` | Uses the Lesson 3 chat, or a prepared list |
| 5 | What stays on the machine, and what you never type | `lesson-05-what-stays-on-the-machine.md` | Paper only |
| 6 | Limits, cost, and when to stop | `lesson-06-limits-cost-and-when-to-stop.md` | Paper, calculator, one electricity bill |

Suggested XP is 30 per lesson (180 for the track), the same as the current Family Co-Learning packs. Prerequisite (recommended, not enforced): the Digital Safety track. Helpful: Open-Source Learning. AI as Thinking Partner is a parallel or follow-on track for older learners.

## Sizing for the teaching computer

Checked on the teaching computer on 1 Dec 2026 with `nvidia-smi`, `free`, `ollama list`, and `ollama ps`, and on the Ollama model pages:

| Item | Value | Source |
|---|---|---|
| Graphics card | NVIDIA GeForce RTX 3060, 12,288 MiB video memory, 170 W power limit | `nvidia-smi` |
| System memory | 61 GB RAM | `free -g` |
| Runner | Ollama 0.30.10, listening on 127.0.0.1 port 11434 | `ollama --version`, `ss` |
| Worked-example model | `qwen2.5:7b`, 4.7 GB file, 7.62B parameters, Q4_K_M, Apache 2.0 | `ollama list`; Ollama model page |
| Larger option, not tested here | `qwen2.5:14b`, 9.0 GB file, 14.8B parameters, Q4_K_M, Apache 2.0 | `ollama list`; Ollama model page |
| Loaded check | `qwen2.5:7b` showed 4.7 GB, 100% GPU, 4096 context | `ollama ps` |

The lessons use the 7B-size model because it was observed to load fully on this card. The 14B file may fit with less room to spare. It was not tested for this track, so the lessons do not claim it does. Models the size of a trillion parameters do not fit, by a rough estimate of about 600 GB (derived in Lesson 2).

## Local delivery plan

1. **Practice runs on Ollama on the teaching computer or a family's own computer.** Ollama listens only on the same computer by default. No new service, hostname, or network setting is needed, and none of the lessons asks anyone to change the Ollama network setting.
2. **Models:** `qwen2.5:7b` for the lessons. Do not use Ollama cloud models. They run on Ollama's servers and need an account.
3. **Where the lessons live:** this folder, `lessons/run-your-own-ai/`. After approval they would be added to the pack catalog in `lesson_packs.py` (as Digital Safety and Math Hall were) and the portal Lesson Library. That wiring is **not** done in this draft.
4. **Human gates stay.** Draft, then human review, then (only if Matthew says yes) a push, then the checks the repository already requires. Nothing is published or posted by this draft. Anything later posted to Facebook, Instagram, or WhatsApp also goes on the public lessons page and into the portal Lesson Library.
5. **No private data in examples or training sets.** Every name and prompt in these packs is made up. No personal, family, or organization records belong in any prompt or in any future training data.
6. **No new fine-tune is needed** for this track.

## Not done in this draft

- Not wired into `lesson_packs.py`, the Curriculum Map, Family HUD, or the Lesson Library.
- No interactive practice JSON, videos, or social drafts.
- No Spanish.
- The open review items at the end of each lesson pack were settled on 13 Dec 2026: age ranges are labeled as the Institute's suggestion, the Alabama capital is cited to Encyclopedia of Alabama, an Open Library search found no book named Zarnop, and the unrun "turn the internet off" check in Lesson 3 is labeled as an optional extra.
