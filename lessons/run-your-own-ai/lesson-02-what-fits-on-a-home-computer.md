# Run Your Own AI — Lesson 2: What fits on a home computer

**Sequence:** Run Your Own AI (Lesson 2 of 6)  
**Status:** DRAFT ONLY. Needs human approval. Do not post, publish, or send.  
**Who it's for:** Families learning together. The kid layer is written in simple language for younger learners (about ages 8 to 12, a suggestion from the Institute). Stretch notes are for older teens. Works best with a parent or other adult guide. No installing in this lesson.  
**Suggested XP:** 30  
**Hands-on level:** Paper cards and a calculator. Reading numbers off a computer's information screen is a grown-up job.

A model is stored as a big file, and your computer's memory is a hard limit on which models can run at all.

---

## Family Co-Learning Flow

### 1. Warm kid-friendly explanation

Think of a model as a very big recipe book. Before the computer can cook with it, the whole book has to be open on the kitchen table. If the book is bigger than the table, it cannot be opened, no matter how hungry you are.

Three different "amounts of room" matter, and they are easy to mix up:

- **Disk space** is the bookshelf. It is where files are stored when they are not in use.
- **Memory (RAM)** is the kitchen table the whole computer shares.
- **Video memory (VRAM)** is a smaller, faster table that lives on the graphics card. Many models run much faster when they fit there.

A model file that fits on the bookshelf can still be too big for the table.

**"Parameters" are a size, not a score for smartness.** You will see names like "7B" or "14B." The B means billion. It counts how many numbers are stored inside the model. A 14B model has about twice as many numbers as a 7B one. That makes the file bigger. It does **not** automatically make the answers better. Bigger means bigger.

> **Stretch (older teens):** Models are usually stored in a compressed form so they take less room. "4-bit" is one way of saving space by storing each number in fewer bits, and it has a tradeoff in quality that this lesson does not try to measure. You can work out roughly how much room one number takes from a model's listed file size and parameter count. See the worked example.

#### Worked example — how much room does one number take?

Two real models, taken from the Ollama model pages and a real computer's model list, checked 1 Dec 2026:

- `qwen2.5:7b`: file size **4.7 GB**, about **7.62 billion** parameters, stored in a "Q4_K_M" 4-bit-style format.
- `qwen2.5:14b`: file size **9.0 GB**, about **14.8 billion** parameters, same format.

Work out bits per parameter: 1 byte is 8 bits.

- 7B model: 4.7 GB × 8 ÷ 7.62 billion = about **4.9 bits** per parameter.
- 14B model: 9.0 GB × 8 ÷ 14.8 billion = about **4.9 bits** per parameter.

Both land near 5 bits. (The numbers are rounded, so the answer is "about," not exact.)

Now try a model with **1 trillion** parameters (1,000 billion), using the same rule of thumb:

- 1,000 billion × 4.9 bits ÷ 8 = about **610 billion bytes, or roughly 600 GB**. This is an **estimate** from the rule above, not the size of a specific model.

On the teaching computer used for this track, the graphics card has **12 GB** of video memory and the machine has about **61 GB** of RAM (both read from that machine on 1 Dec 2026). 600 ÷ 12 = 50, so the estimated file is about 50 times the size of the card's memory. 600 ÷ 61 is about 10, so it is also about 10 times the size of all the RAM. It does not fit. A 4.7 GB file fits easily. The 9.0 GB file is closer: it can fit in 12 GB with some room left, but it depends on what else is using the card.

### 2. Parent Coach Insight

- **File size is a minimum, not the whole need.** The model also needs working room while it answers, and that grows with how much text it is holding in the conversation. Ollama's documentation says its default conversation window is 4096 tokens (a token is a small piece of text) and that this can be changed. A bigger window uses more memory.
- **Check, don't guess.** Ollama's `ollama ps` command shows whether a loaded model is "100% GPU", "100% CPU", or split between the two. On the teaching computer, `qwen2.5:7b` showed 4.7 GB, 100% GPU, with a 4096-token window on 1 Dec 2026. We did **not** test `qwen2.5:14b` on that computer for this lesson, so we do not claim it fits comfortably. A family should run the check on its own machine.
- **Models that are too big can sometimes still run, slowly.** If part of a model sits in regular RAM instead of video memory, it can run but usually much more slowly. This pack does not give a speed number because none was measured for it.
- **Some models are "mixture-of-experts."** They can have many total parameters but use only some of them for each piece of text. That can change what fits. This lesson mentions it only as a possibility and makes no claim about any specific model.
- **No buying advice.** This track does not recommend buying new hardware. The 7B-size model used in the lessons ran fully on the teaching computer's 12 GB card. This pack does not say what other computers can run, so check your own.

### 3. Reflection question

If a bigger model is not automatically smarter, why do people still talk so much about size? What would you want to find out before picking one?

### 4. Practical family activity

Make three cards on paper. On each, write a name and a size:

- **Card A:** "Small model, 4.7 GB" (the 7B model above).
- **Card B:** "Medium model, 9.0 GB" (the 14B model above).
- **Card C:** "1 trillion parameters, roughly 600 GB (estimate)."

Make three places on the table: **fits**, **maybe, depends on what else is using memory**, and **does not fit**. A grown-up reads aloud how much memory your own computer has (from its system information screen, or, for a graphics card, from its specifications). Together, place each card, and say why. If you want to check a number, do the bits-per-parameter division from the worked example with a calculator.

### 5. Mark Complete + Earn XP

When your family has done the activity and talked about the reflection question, mark the lesson complete to earn XP.

---

## Appendix

### Learning goals

- Explain that a model's file size and the computer's memory set a hard limit on what can run.
- Tell disk space, memory, and video memory apart.
- Explain that "parameters" count a model's size, and that this lesson does not claim bigger means smarter.
- Estimate roughly how much room a model needs using file size and parameter count.

### Practice problems (easy → hard)

1. What does the "B" in "7B" stand for?
2. Disk space, memory (RAM), video memory: which one is the "bookshelf"?
3. A model file is 4.7 GB and has 7.62 billion parameters. About how many bits does each parameter take? (Use 1 byte = 8 bits. Round to one decimal place.)
4. Using about 4.9 bits per parameter, about how big is a 1-trillion-parameter model in gigabytes? Say it is an estimate.
5. Stretch: a 9.0 GB model file and a graphics card with 12 GB of video memory. Why can't we say for sure that it fits?

### Answer key

1. Billion. 2. Disk space. 3. 4.7 × 8 = 37.6, and 37.6 ÷ 7.62 is about 4.9 bits. 4. 1,000 billion × 4.9 ÷ 8 = about 612 billion bytes, so roughly 600 GB (an estimate). 5. The model needs working room for the conversation on top of the file, and other programs may already be using some of the card's memory.

### Three common mistakes (and how to spot them)

1. **Mixing up disk space and memory.** If a file "fits" on the disk but the program will not start, ask whether it fits in memory.
2. **Treating parameter count as smartness.** It is a size. Do not use it as a score.
3. **Treating a rule of thumb as an exact fact.** "About 4.9 bits" is a result of rounding. Say "about."

### Check for understanding (3 questions)

1. Why might a model file fail to run even if you have enough disk space?
2. What is the difference between disk space and memory in this lesson?
3. On a computer with 12 GB of video memory, which is more realistic: a model whose file is 4.7 GB, or one that is estimated to be about 600 GB? Why?

### Steelman for and against this lesson's framing

For: a simple size rule gives a family a way to say "that will not fit" before spending hours on a download. Against: the rule is rough. Real memory use depends on the model's format, the conversation length, and other programs, so the only reliable answer is to check on the real machine. Both are fair, and families can discuss them.

## Sources

- Model file size, parameter count, and quantization label for `qwen2.5:7b` (4.7 GB, 7.62B, Q4_K_M) and `qwen2.5:14b` (9.0 GB, 14.8B, Q4_K_M): Ollama model pages for qwen2.5, read 1 Dec 2026. The same file sizes were read from `ollama list` on the teaching computer on 1 Dec 2026.
- The teaching computer's hardware (RTX 3060 with 12,288 MiB video memory; 61 GB RAM): read from `nvidia-smi` and `free` on 1 Dec 2026.
- The `qwen2.5:7b` run (4.7 GB, 100% GPU, 4096 context) was read from `ollama ps` on 1 Dec 2026.
- Ollama's default conversation window of 4096 tokens and what the `ollama ps` Processor column shows: Ollama documentation, FAQ page, read 1 Dec 2026.
- Bits per parameter (about 4.9) and the 600 GB figure are derived by arithmetic from the numbers above and are labeled as estimates.
- Whether `qwen2.5:14b` runs fully on a 12 GB card alongside other programs was not tested for this pack, and this lesson makes no claim that it does.
- The age range is a suggestion from the Institute, not a figure from an outside source.
