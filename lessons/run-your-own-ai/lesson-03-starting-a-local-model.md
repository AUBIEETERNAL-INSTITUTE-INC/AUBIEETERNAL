# Run Your Own AI — Lesson 3: Starting a local model

**Sequence:** Run Your Own AI (Lesson 3 of 6)  
**Status:** DRAFT ONLY. Needs human approval. Do not post, publish, or send.  
**Who it's for:** Families learning together. The commands are for a teen or a parent to type. Younger learners can watch, name the three pieces, and ask what each step is for (about ages 8 to 12 for the watching part, a suggestion from the Institute). A grown-up must be present for the whole lesson.  
**Suggested XP:** 30  
**Hands-on level:** A few typed commands on a computer your family already controls. If that is not possible, a grown-up can run them as a demonstration, or the family can skip the typing and do only the pieces-and-picture part.

A local model has three pieces (the model file, a program that runs it, and a window to chat in), and you can check for yourself that a conversation is happening on your own computer.

---

## Family Co-Learning Flow

### 1. Warm kid-friendly explanation

Remember the recipe book from Lesson 2? Now we need three things to cook with it:

1. **The model file.** The recipe book itself. It lives on the computer's disk.
2. **The runner.** The cook. A program that opens the recipe book and does the work. In this track the runner is a free program called **Ollama**.
3. **The chat window.** The counter where we place our order and the answer comes back. Ollama can show a simple text window in the terminal. Other programs can give a prettier one.

If the model file and the runner are already on the computer, the cook does not have to phone anyone to answer a question.

Here is the whole trip, step by step. A grown-up types these in a terminal window on a computer that already has Ollama set up:

- `ollama list` shows which models are already on this computer.
- `ollama run qwen2.5:7b` starts a chat with that model. Type a question, press Enter, and the answer appears. Type `/bye` to leave the chat.
- `ollama ps` shows which model is loaded right now and whether it is using the graphics card ("GPU") or the regular processor ("CPU").
- `ollama stop qwen2.5:7b` unloads the model from memory when you are done.

> **Stretch (older teens):** The word after `ollama run` is a model name. `qwen2.5:7b` means the "qwen2.5" family, the "7b" size. If a name is not already on your list, running it will try to download it, which uses a lot of data and disk space. That is a grown-up decision, not a default.

#### Worked example — Ben's first local question

Ben and a parent open a terminal on the family laptop.

- They type `ollama list` and see that `qwen2.5:7b` is on the list, at 4.7 GB.
- They type `ollama run qwen2.5:7b` and ask a made-up, non-personal question: "What rhymes with cat?"
- They get an answer. They leave the chat with `/bye`.
- They type `ollama ps` and see the model listed as loaded, using the GPU. They know the model is loaded **on this computer** because `ollama ps` lists it, and because the line shows how much of the model is in the graphics card's memory.
- They type `ollama stop qwen2.5:7b`. Typing `ollama ps` again shows it is no longer loaded.

On the teaching computer on 1 Dec 2026, `ollama ps` showed `qwen2.5:7b` at 4.7 GB, "100% GPU," with a 4096 context, and Ollama's own listing also shows the file on that computer's disk.

### 2. Parent Coach Insight

- **Install from the source.** If your computer does not have Ollama, follow Ollama's own download instructions for your system, from Ollama's official website. This pack does not give install steps, because they differ between systems and have not all been tested here. Be careful with any command you copy from the internet: do not run something you do not understand.
- **Downloading a model is a decision.** The 7B model used here is a 4.7 GB file. A 9.0 GB file is also listed in the same family. Plan for your internet data limit and your free disk space.
- **Use local models only.** Ollama also offers "cloud" models that run on Ollama's servers and need an Ollama account. This track does not use them and does not sign in. Pick a model you can see in `ollama list` after downloading it yourself.
- **Leave the network setting alone.** Ollama listens only on the same computer by default (address 127.0.0.1, port 11434). Ollama's documentation says a setting called `OLLAMA_HOST` can change this. Changing it can let other devices reach Ollama, so a family should not change it without a clear reason.
- **How to check it is local.** The simplest check is the one above: `ollama ps` shows the model loaded on your machine. A second check, only if a grown-up chooses to: with the grown-up's help, turn off the computer's internet connection (for example, turn Wi-Fi off), ask one made-up question, and see that an answer still comes. Then turn the connection back on. This step has **not** been tested for this pack on the teaching computer, because changing its network was out of scope, so treat it as an optional extra and use `ollama ps` as the main check.
- **Do not run `ollama rm`.** That command deletes a model file. It is not part of this lesson.

### 3. Reflection question

What are the three pieces, and which one would you want to understand better before you trusted the answers?

### 4. Practical family activity

If your family has Ollama set up: with a grown-up, run `ollama list`, then `ollama run qwen2.5:7b` (or a small model already on your list), and ask **one made-up, non-personal question**, such as "Give me three names for a pretend robot dog." Leave with `/bye`. Run `ollama ps` and read the Processor column out loud. Run `ollama stop` for the model name. Write down in one sentence how you know the model is on your own computer.

If your family does **not** have Ollama set up, do not install anything just for this lesson. Instead, a grown-up can read these steps aloud while you draw the three pieces (file, runner, window) and label where each one lives.

### 5. Mark Complete + Earn XP

When your family has done the activity and talked about the reflection question, mark the lesson complete to earn XP.

---

## Appendix

### Learning goals

- Name the three pieces: the model file, the runner (Ollama in this track), and the chat window.
- Follow a short, documented start and stop path on a computer the family controls, or watch a grown-up do it.
- Write down one way to tell that the model is running on your own computer.

### Practice problems (easy → hard)

1. Name the three pieces needed to chat with a local model.
2. Which command shows which models are already on the computer?
3. Which command shows which model is loaded right now?
4. What does it mean when `ollama ps` shows "100% GPU"?
5. Stretch: why is it a grown-up decision to run a model name that is not on your list yet?

### Answer key

1. The model file, the runner (Ollama), and the chat window. 2. `ollama list`. 3. `ollama ps`. 4. The whole loaded model is in the graphics card's memory (Ollama's documentation lists "100% GPU" as "the model was loaded entirely into the GPU"). 5. It will try to download the model, which uses a lot of internet data and disk space (the 7B model here is 4.7 GB).

### Three common mistakes (and how to spot them)

1. **Typing a model name that is not on the list.** If a long download starts, stop and ask the grown-up before it finishes.
2. **Leaving the model loaded.** By default Ollama keeps a model in memory for about 5 minutes after you stop. `ollama stop` unloads it sooner.
3. **Copying commands you do not understand.** If you cannot say what a command does, do not run it.

### Check for understanding (3 questions)

1. What are the three pieces (file, runner, window)?
2. How can you check that a conversation is not depending on a remote chatbot?
3. Why does this lesson use a 7B-size model on a computer with a 12 GB card, instead of the largest model you have heard of?

### Steelman for and against this lesson's framing

For: typing a few commands and seeing the loaded model on your own machine makes "local" real instead of a slogan, and it builds skill and confidence. Against: terminal commands are a lot for many families, a download is a real cost, and a polished website needs none of it. Both are fair, and families can discuss them.

## Sources

- Commands `list`, `run`, `ps`, `stop`, `rm`, `pull`, `signin` exist in Ollama version 0.30.10, read from `ollama --help` on the teaching computer on 1 Dec 2026.
- A short run of `ollama run qwen2.5:7b` with made-up questions and `ollama ps` showing 4.7 GB, 100% GPU, 4096 context: run on the teaching computer on 1 Dec 2026.
- Ollama listens on 127.0.0.1 port 11434 by default; `OLLAMA_HOST` changes the address; models stay loaded for 5 minutes by default; `ollama stop` unloads; what the `ollama ps` Processor column means: Ollama documentation, FAQ page, read 1 Dec 2026.
- Ollama cloud models need an account and run on Ollama's servers: Ollama documentation, Cloud page, read 1 Dec 2026.
- The "turn the internet off and ask again" check was not run on the teaching computer for this pack. It is an optional extra, and `ollama ps` is the main check.
- Install steps for each operating system were not tested and are not included. Families should use the runner's official download page.
- The age range is a suggestion from the Institute, not a figure from an outside source.
