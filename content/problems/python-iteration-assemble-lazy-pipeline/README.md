---
name: python-iteration-assemble-lazy-pipeline
title: What went wrong most often?
tags: [python, iteration, generators, files]
difficulty: Intermediate
---

## Statement

A server writes a line for everything that happens. After a month there are 50 gigabytes, and the question is which part of the program reports the most errors. Reading the file into a list is out of the question. A chain of small steps can do it, each of which takes one line, does one thing, and passes on what is left.

A good line has three parts, divided by blanks: a level, the name of a module, and a message, which may have blanks itself.

```text
ERROR database connection lost after 30 s
INFO  web request served
```

Write two functions.

`records(lines)` is a generator. For each good line it hands out the tuple `(level, module, message)`. Empty lines and lines with fewer than three parts are passed over, and so is the line break at the end.

`top_errors(lines, n)` returns the `n` modules with the most lines of the level `ERROR`, as pairs `(module, count)`, the most frequent first. If two are equally frequent, the one whose name comes first in the alphabet goes first.

### Example

```python
log = """INFO web started
ERROR database connection lost after 30 s
ERROR web no route for /favicon.ico

ERROR database connection lost after 30 s
broken line
WARNING disk 91% full
""".splitlines(keepends=True)
print(next(records(log)))
print(top_errors(log, 2))
```

```text output
('INFO', 'web', 'started')
[('database', 2), ('web', 1)]
```

### Rules

- Between two parts there may be any number of blanks. Blanks inside of the message stay as they are.
- Never hold more than one line at a time. Only the counts are kept.
- With fewer than `n` modules, return those that there are.

### Hints

<details>
<summary>Hint 1: three parts and no more</summary>

`line.split()` cuts at every blank, also in the message. The second argument of `split` limits the number of cuts. How many do you need for three parts?

</details>

<details>
<summary>Hint 2: counting</summary>

`collections.Counter` counts anything that one can walk through, a generator expression too: the module of each record that is an error.

</details>

<details>
<summary>Hint 3: two orders at once</summary>

`Counter.most_common(n)` keeps equally frequent ones in the order in which they came in. For the order that is asked for, sort the pairs with a key of two parts: the count, falling, and the name, rising. How do you turn a number around?

</details>

## Theory

### Small steps that do not know each other

`records` knows how a line is written and nothing about errors. The next step knows about errors and nothing about lines. Each can be tested with a list of three lines, and used again: for "how many warnings per day", only the last step changes. This is the same idea as in the shell, `grep ERROR log | cut -d' ' -f2 | sort | uniq -c`, where each program reads one line at a time as well.

### What has to be kept

A pipeline can only forget what the answer does not need. A sum, a count or a maximum needs one number, whatever the length of the input. Counts per module need one number per module. A median, or sorting, needs everything, and there a pipeline of generators ends, or one accepts an approximate answer.

## Explanation

`line.split(None, 2)` cuts at any stretch of blanks, twice at most. The first argument, `None`, makes the difference: `line.split(" ", 2)` would find empty parts between two blanks. It leaves the blanks at the end alone, so the line break is taken off with `rstrip` or `strip` before.

`heapq.nsmallest` or a full sort of the counts: with some dozens of modules, it makes no difference.

An open file can be handed in as it is, since it hands out one line at a time:

```python
with open("server.log") as file:
    print(top_errors(file, 5))
```

The `with` has to stay open until the last step is done. A generator that is returned from inside the `with` and used later finds the file closed.

## Afterwards

<details>
<summary>How can Python count something in a file of 50 gigabytes with little memory?</summary>

With a chain of generators: each step takes one line, passes on what is left, and forgets it. Only the counts are kept.

</details>

<details>
<summary>For which questions does a pipeline that forgets not work?</summary>

For those whose answer depends on all values at once, such as sorting or the exact median.

</details>

<details>
<summary>What does `line.split(None, 2)` return?</summary>

At most three parts: the first two words and the rest of the line, however many blanks stand between them.

</details>
