# Run Your Own AI — Lesson 4: Asking, then checking

**Sequence:** Run Your Own AI (Lesson 4 of 6)  
**Status:** DRAFT ONLY. Needs human approval. Do not post, publish, or send.  
**Who it's for:** Families learning together. The kid layer is written in simple language for younger learners (about ages 8–12, a suggestion only [VERIFY]). Stretch notes are for older teens. Works best with a parent or other adult guide. Pairs with the AI as Thinking Partner track for older learners.  
**Suggested XP:** 30  
**Hands-on level:** Uses the local model from Lesson 3 if your family has it, or a printed list of answers a grown-up prepared from the worked example. Checking uses a calculator, an atlas or book, or a finished Institute lesson.

A model's answer is a draft that sounds sure, not a proof, so the habit to build is to ask, then check what you can check.

---

## Family Co-Learning Flow

### 1. Warm kid-friendly explanation

A model is good at sounding sure. **Sounding sure is not the same as being right.** The model builds its answer by guessing the next piece of text. It can guess well, and it can guess wrong in the same confident voice.

So we use a two-step habit: **ask, then check.**

- **Ask** a question you can check.
- **Check** the answer against something that is not the model: a calculator, a map, a book, or a lesson you already finished.
- **Label it:** "checked and ok," "checked and wrong," or "could not check."

Some questions are easy to check (a sum, a spelling, a state capital). Some are not (what your family should do about something hard). The model can help you think about the second kind, but it cannot settle it for you.

> **Stretch (older teens):** Try asking the model to show its steps, then redo each step yourself. A wrong step is easier to spot than a wrong final answer. And remember that if you tell the model a made-up fact inside the question, it may treat the fact as real. See the worked example.

#### Worked example — three questions, one run

On 1 Dec 2026, one run of `qwen2.5:7b` on the teaching computer gave these answers. A different run, a different model, or a different day could give different answers. That is part of the lesson.

1. **"What is 47 + 38? Answer with just the number."** The model said **85**. Check with a calculator: 47 + 38 = 85. **Checked and ok.**
2. **"What is the capital of Alabama? One word."** The model said **Montgomery**. Check in an atlas or a book: the capital of Alabama is Montgomery. **Checked and ok.**
3. **A made-up book.** We asked about a children's book that we invented on the spot, titled "The Lemon Tide of Zarnop," by an author we also invented. The model answered as if the book were real. It said it was a children's book published in 2011 by that author, that it likely had fantasy and adventure for young readers, and then said the plot details were "not widely documented." Most of its answer repeated what we had told it and guessed the rest. **There is no such book.** We could not check it against anything, because we made it up. **Could not check, and not to be trusted.**

The first two answers happened to be right, and that is nice. They still needed checking, because that is the habit. The third answer shows why.

### 2. Parent Coach Insight

- **This is the family version of two ideas in the Institute's AI as Thinking Partner track:** the confidence problem and when to push back. It also borrows from steelmanning (asking for the strongest case on the other side).
- **A fluent answer is not evidence.** A local model is not more truthful than a website model just because it is local. The claim here is only that you can see the setup and keep the text on your own machine.
- **Pick checkable questions to practice on.** Sums, spellings, dates in a book you own, or the answer to something in a finished Institute lesson. Avoid practicing on medical, legal, safety, or money-decision questions. For those, a trusted adult or a qualified professional is the right check.
- **Do not paste private documents** into the prompt, even to "see what it says." Lesson 5 covers this.
- **A model can echo the question.** The made-up book above is a small example: the model repeated details it was handed. It is a good moment to say out loud that the model has no way to look up a real library shelf unless it was given one.
- **Be honest about what one run shows.** The worked example is one run on one day. This pack does not claim the model will make the same mistake again, or that any other model will.

### 3. Reflection question

Can you think of a time when someone sounded very sure and was wrong? What did you do to find out?

### 4. Practical family activity

Each person writes down **two** questions to ask the model: one that can be checked (a short sum, a spelling, a state capital) and one made-up thing that does not exist (an invented book, an invented animal, an invented place). Ask the model both (with Lesson 3's chat window if you have it, or with a grown-up asking on the family's behalf). For each answer, write one of three labels: **checked and ok**, **checked and wrong**, or **could not check**. For the made-up one, talk about how you can tell it is made up, and how the answer made it sound real. Do not use real names, addresses, or private facts in any question.

### 5. Mark Complete + Earn XP

When your family has done the activity and talked about the reflection question, mark the lesson complete to earn XP.

---

## Appendix

### Learning goals

- Treat a fluent answer as a draft, not as proof.
- Practice one check: ask a question you can verify, then verify it against something that is not the model.
- Know that a local model can be wrong, out of date, or overconfident.

### Practice problems (easy → hard)

1. The model says 47 + 38 = 85. What is one way to check it?
2. The model says the capital of Alabama is Montgomery. Name one thing you could check it against.
3. You make up a book title and ask the model about it. It answers as if the book is real. Is the book now real? Why not?
4. Give one question you can check and one question you should not expect the model to settle for you.
5. Stretch: you ask the model to show its steps for 47 + 38. How does that help you check?

### Answer key

1. Use a calculator, or add the tens and ones by hand (40 + 30 = 70, and 7 + 8 = 15, and 70 + 15 = 85). 2. An atlas, a book, or a trusted map. 3. No. A confident answer does not make a made-up thing real. 4. Any checkable question, such as a sum, and any family decision, such as what to do about something hard. 5. You can redo each step yourself and find the one that is wrong, if there is one.

### Three common mistakes (and how to spot them)

1. **Believing a sure-sounding answer.** Ask, "How could I check this?" before you accept it.
2. **Checking only the answers you doubt.** Practice by checking the ones that look right, too.
3. **Putting a made-up fact in the question and trusting the answer.** The model may go along with it. Say out loud which parts you invented.

### Check for understanding (3 questions)

1. Why is a confident tone not evidence?
2. Give one example of a question you can check, and one that you should not expect the model to settle.
3. What should you do if the model's answer disagrees with a source you trust?

### Steelman for and against this lesson's framing

For: a habit of checking helps with every source, not just models, and it keeps a family in charge of its own thinking. Against: checking takes time, and for some questions there is nothing easy to check against, so the habit cannot always be used. Also, a model that is right most of the time can make families stop checking. Both are fair, and families can discuss them.

## Sources and [VERIFY] list

- The three questions and answers in the worked example come from one run of `qwen2.5:7b` through `ollama run` on the teaching computer on 1 Dec 2026. The raw output was kept by the Institute. The answers vary between runs.
- 47 + 38 = 85 is worked out in the pack.
- The capital of Alabama is Montgomery. [VERIFY] Confirm against an atlas or an official state source before this pack goes out.
- The book "The Lemon Tide of Zarnop" and its author were invented for this lesson. No such book is known to exist. [VERIFY] A human reader should do one quick search to be sure no real book shares the title before this pack goes out.
- The statement that a local model "is not more truthful than a website model just because it is local" is a cautious statement and not a measured comparison.
- [VERIFY] The age range is a suggestion only and has not been checked against an outside source.
