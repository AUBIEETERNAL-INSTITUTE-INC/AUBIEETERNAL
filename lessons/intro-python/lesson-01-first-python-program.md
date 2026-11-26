# Lesson 1 — Your first Python program: print, names, and small helpers

**Who it's for:** Families learning together. The kid layer is written in simple language for younger learners (about ages 8–10). Optional stretch notes for older kids (about ages 11–12) are in the grown-up guide section. No coding experience is needed.

**Time:** about 30 minutes, with a grown-up sitting alongside.

## Family Co-Learning Flow

### 1. Warm kid-friendly explanation

Python is a language you use to give a computer clear instructions. A computer does exactly what you write, in order, one line at a time. It never guesses what you meant. That is why a computer is a great place to practice being clear.

#### Idea 1: print shows a message

The word `print` tells Python to show something on the screen. Put the message inside the brackets, between quote marks.

```python
print("Hello, world!")
```

This shows: Hello, world! The quote marks tell Python "this is words, not an instruction". The quote marks are not shown. Capital letters and punctuation count, so Hello and hello are different.

#### Idea 2: a variable is a labeled box

A variable is a name that holds a value, like a labeled box. You make one with an equals sign.

```python
coins = 7
```

Now the box called `coins` holds 7. You can change what is in the box using what is already in it.

```python
coins = coins + 5
print(coins)
```

Python works out the right side first (7 plus 5 is 12), then puts 12 in the box. This shows 12. Pretend coins are fine to practice with; nothing here is real money.

#### Idea 3: a function is a small helper you make

A function is a small helper with a name. You give it something, and it gives something back using `return`.

```python
def double(n):
    return n * 2
```

The word `def` means "I am making a helper". The name is `double`. It takes one thing, called `n`. The line that starts with `return` is the answer it hands back. The line under `def` is pushed in (indented) by four spaces; that is how Python knows it belongs to the helper. Now `double(4)` gives back 8.

### 2. Parent Coach Insight

You do not need to know Python. Your job is to ask questions and let your learner try things. When the code does not work, that is useful information, not a failure. Python will usually say what it could not understand and on which line.

#### What each exercise practices

- Exercise 1 practices exactness: the message must match, including capital letters and punctuation.
- Exercise 2 practices the idea that a variable can change, and that the right side of an equals sign is worked out first.
- Exercise 3 practices breaking a task into a named, reusable piece.

#### How the checking works

Each exercise has a few small checks written ahead of time. Press Run and the page tells you which checks passed and gives a short hint for the ones that did not. The code runs only inside your own web browser. Nothing you type is sent anywhere, and the page keeps no name or personal details. The family progress view only counts how many exercises were completed.

#### Stretch notes for older learners

Ask: what happens if you write `coins = coins + 5` before `coins = 7`? Python stops with a message that the name is not found, because the box does not exist yet. Ask them to predict, then try it. Also try `double("ha")` and talk about why the answer is different from a number.

### 3. Reflection question

Python does exactly what you write, not what you meant. Tell about a time when a clear instruction made something easier, or an unclear one caused a mix-up. What would you change to make it clearer?

### 4. Practical family activity

Write a "recipe" for making a sandwich as numbered steps, with no guessing allowed. Have one person follow the steps exactly as written, like a computer, and see where the steps are not clear enough. Then fix the steps together. Finish by doing the three exercises on this page.

### 5. Mark Complete + Earn XP

Internal note, not shown to learners.

## Appendix

### Learning goals

- Use `print` to show a message exactly.
- Make a variable, change it, and show it.
- Make a small function with `def` and `return`, and use it.
- Read a simple Python message and find the line it points to.

### Three common mistakes (and how to spot them)

1. Forgetting the quote marks around words: Python then looks for a name that does not exist.
2. Putting a single equals sign where you wanted to compare, or reading `coins = coins + 5` as a puzzle. It means: work out the right side, then store it.
3. Forgetting `return`: the helper does its work but hands nothing back.

### Check for understanding (3 questions)

1. What does `print("Hi")` show on the screen?
2. If `coins = 7` and then `coins = coins + 5`, what is in `coins`?
3. What does the word `return` do in a function?

**Answers**

1. Hi
2. 12
3. It hands the answer back to whoever used the function.
