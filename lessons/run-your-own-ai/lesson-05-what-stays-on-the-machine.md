# Run Your Own AI — Lesson 5: What stays on the machine, and what you never type

**Sequence:** Run Your Own AI (Lesson 5 of 6)  
**Status:** DRAFT ONLY. Needs human approval. Do not post, publish, or send.  
**Who it's for:** Families learning together. The kid layer is written in simple language for younger learners (about ages 8 to 12, a suggestion from the Institute). Stretch notes are for older teens. Works best with a parent or other adult guide. Builds on the Digital Safety track and does not repeat its password lessons.  
**Suggested XP:** 30  
**Hands-on level:** Paper and pencil. Nothing is typed into a computer in this lesson.

Running a model on your own computer keeps your questions from traveling to a company, but it does not make everything you type private, so every family needs a short rule about what never goes into a prompt.

---

## Family Co-Learning Flow

### 1. Warm kid-friendly explanation

Here is a simple test: **would you write it on a postcard?** A postcard can be read by anyone who picks it up. If you would not write something on a postcard, do not type it into a model.

Three kinds of things to sort:

- **OK to ask:** made-up or general questions. "What rhymes with cat?" "Why is the sky blue?"
- **Ask a parent first:** things that are about your family or your life, even if they seem harmless. For passwords, a good habit is this: a grown-up can make a long passphrase from several unrelated words, or use a password manager, which is one option CISA suggests for creating and storing long, unique passwords.
- **Never type:** passwords, secret recovery words (like a seed phrase), codes sent to your phone, bank or card numbers, a home address, full names of children, health details, or other people's private facts.

When you practice with a model, use **made-up names**. A password or a secret phrase is never a practice prompt, not even as a "bad example."

Why does this matter even when the model is on your own computer? Because the computer may remember. A chat window can keep a list of what was typed. A shared computer can be seen by everyone who uses it. A backup can copy files somewhere else.

> **Stretch (older teens):** "On my own computer" removes one path (your text going to a company's servers). It does not remove the others: history saved on the disk, other people with access, backups and synced folders, and anything you paste in from somewhere else. Privacy is a set of habits plus a setup, not one switch.

#### Worked example — the three-column house rule

The Rivera family makes a made-up house rule:

| OK to ask | Ask a parent first | Never type |
|---|---|---|
| "Why is the sky blue?" | "Write a poem about our dog, Pepper." | A password or a code sent to a phone |
| "Give me a name for a pretend robot." | "Help me write a note to my aunt." | Our home address |
| "What is 12 times 6?" | A question about something that happened at home | A sibling's full name and where they go each day |

They practice saying out loud: **"We will not type that."** When Dad asks the model, "Write a poem about our dog, Pepper," they pause. The pet's name is a harmless detail to many people, but they remember that some sites use a pet's name as a password question, so they decide to use a made-up name, "Biscuit," instead.

### 2. Parent Coach Insight

- **Chat history lives somewhere.** Chat windows, including ones that run on your own computer, may keep a history of what was typed until someone clears it. Look in the program's settings for how to see and delete history. This pack does not describe any one program's settings, because they differ and were not all checked.
- **Ollama runs locally.** Ollama's documentation says that when you run models locally, Ollama does not see your prompts or data. It is a different case if you choose a cloud model, which this track does not use.
- **By default only that computer can reach Ollama.** Ollama's default setting listens on the same computer only. If someone changes the setting that controls this, other devices could reach it. A family should leave that setting alone unless a grown-up has a clear reason.
- **Shared accounts need the same care as a shared notebook.** Anything one person types, another person who opens the computer may be able to see.
- **Treat backups and synced folders as copies.** If a folder is copied to an online service, text saved in it is copied too.
- **This lesson is not a full security plan.** It gives a family a short rule they can keep. For passwords, two-step checks, and app settings, use the Digital Safety track.

### 3. Reflection question

What is one thing you would be happy to tell a model, and one thing you would never want written on a postcard? What is the difference between them?

### 4. Practical family activity

Make a one-page house rule with three columns: **OK to ask**, **Ask a parent first**, and **Never type**. Write at least three examples in each column. Use made-up examples only. **Do not write any real password, code, address, or secret, even as a "bad example."** Then practice: a grown-up reads a made-up prompt aloud, and everyone says which column it belongs in. Practice saying, "We will not type that." Put the page near the computer.

### 5. Mark Complete + Earn XP

When your family has done the activity and talked about the reflection question, mark the lesson complete to earn XP.

---

## Appendix

### Learning goals

- List kinds of information that should never be typed into any model: passwords, codes, secret recovery words, card numbers, home addresses, full names of children, health details, and other people's private facts.
- Explain that "local" reduces what is sent out but does not make a shared computer private.
- Agree on a short family rule the family can actually keep.

### Practice problems (easy → hard)

Sort each made-up prompt into **OK to ask**, **Ask a parent first**, or **Never type**:

1. "Why do leaves change color in the fall?"
2. "Here is my password: (a real password)."
3. "Help me write a thank-you note to a pretend friend named Sam."
4. "Our front door code is (a real code). Is that a good code?"
5. Stretch: "Write a birthday poem for my little sister, using her full name and the street where she lives."

### Answer key

1. OK to ask. 2. Never type. 3. OK to ask, because the friend is made up. 4. Never type. 5. Never type: a child's full name together with where she lives. With a made-up name and no street, it becomes OK to ask.

### Three common mistakes (and how to spot them)

1. **Using real details "just to test."** Make the names up.
2. **Thinking the chat disappears when you close the window.** It may be saved. Look in the program's settings.
3. **Assuming everyone in the house sees the same rules.** A family rule works only if everyone has agreed to it.

### Check for understanding (3 questions)

1. Name three kinds of information that should never go into a prompt.
2. Does running the model on your computer mean no one in the house can see what was typed? Why or why not?
3. What is one house rule your family agreed on?

### Steelman for and against this lesson's framing

For: a short rule that everyone remembers protects a family better than a long policy no one reads, and a local model makes it easier to keep private things out of other companies' hands. Against: rules can be too strict to follow, and the biggest risks may be somewhere else (a weak password, a shared account). The model is only one small piece. Both are fair, and families can discuss them.

## Sources

- Ollama does not see prompts or data when you run locally; cloud models are a separate case: Ollama documentation, FAQ page ("Does Ollama send my prompts and answers back to ollama.com?"), read 1 Dec 2026.
- Ollama listens on the same computer only by default (127.0.0.1, port 11434), and `OLLAMA_HOST` changes it: Ollama documentation, FAQ page, read 1 Dec 2026.
- That chat programs may save a history until it is cleared is a general statement, not a check of any one program. Check the settings of the program the family uses.
- CISA's "Use Strong Passwords" page says common identifying information, like birthdays and pet names, is not safe for protecting important accounts (checked 13 Dec 2026).
- All names and prompts in this pack are made up.
- The age range is a suggestion from the Institute, not a figure from an outside source.
