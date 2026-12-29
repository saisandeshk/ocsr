---
name: sys-fork-outputs
title: Everything a program with fork can print
tags: [processes, fork, search]
difficulty: Advanced
---

## Statement

After a `fork` there are two processes, and nobody promises which one goes on first. So one program can print several texts, and a test that has seen one of them proves little. You write a tool that finds all of them.

A program is a list of steps:

| step | in C |
| --- | --- |
| `("print", text)` | `write(1, text, ...)`, at once and in one piece |
| `("fork", child)` | `if (fork() == 0) { child }`, where `child` is a list of steps |
| `("wait",)` | `wait(NULL)` |
| `("exit",)` | `_exit(0)` |

The child does the steps in `child`, and then it goes on with what comes behind the `fork`, like the parent, unless it reaches an `exit` before. So `("fork", [])` is the bare `fork();`.

Write two functions.

- `processes(program)` returns how many processes there are in total, the first one included.
- `outputs(program)` returns the set of all texts that can stand on the screen at the end, when all processes have ended.

### Example

One `fork` with a child that does not exit. The parent waits in the second program and not in the first one. The last program is three bare forks with a digit behind each.

```python
child = ("fork", [("print", "b")])
print(sorted(outputs([("print", "a"), child, ("print", "c")])))
print(sorted(outputs([("print", "a"), child, ("wait",), ("print", "c")])))

program = []
for digit in "012":
    program += [("fork", []), ("print", digit)]
print(processes(program), len(outputs(program)))
```

```text output
['abcc', 'acbc']
['abcc']
8 279
```

### Rules

- `wait` lets the process go on as soon as one of its children has ended, and each `wait` uses up one ended child. If there is no child left to wait for, it goes on at once.
- A process waits only for its own children, not for theirs. A process that has ended does not end its children: they go on.
- A process ends with `exit`, or when it has no steps left.
- `text` can have several letters, and they are never separated by those of another process. It can be empty.
- `outputs([])` is `{""}`. The program is not changed.
- There are at most eight processes, and the search has to remember what it has seen: the last program of the example has far more orders than outputs.

### Hints

<details>
<summary>Hint 1: count before you search</summary>

At a `fork`, the parent goes on with the rest. The child goes on with `child` and then the rest. Both are programs. So how many processes does a program that begins with a `fork` have?

</details>

<details>
<summary>Hint 2: what is a situation?</summary>

For each process: who its parent is, and which steps it still has to do. If you store this as a tuple of tuples, it can be a key in a dictionary. Which steps are possible next, and in which situation does each lead?

</details>

<details>
<summary>Hint 3: from the end</summary>

Ask for the texts that can still be printed *from a situation on*. For each possible next step it is what this step prints, in front of all that can come after it. With `functools.cache` each situation is computed once.

</details>

## Theory

### A graph instead of a list of orders

Inside one process the steps happen in their order. A `fork` comes before all steps of the child, and the end of a child comes before the `wait` that uses it. Nothing else is promised. Draw an arrow for each of these facts, and you have a graph. Each output belongs to an order of the steps that respects all arrows, and each such order can happen.

With three bare forks and a print behind each, there are 8 processes and 14 prints. The number of orders explodes, but many of them print the same text, and many pass through the same situations. A situation needs to be looked at only once, whatever has happened before it.

## Explanation

The state of the search holds no text. It is tempting to put the text printed so far into it, but then two ways into the same situation with different texts count as two, and nothing is saved. From the end, the texts are built behind the situation, and the memory works.

A child that has been waited for must not count again. The solution gives it no parent. A process that has ended stays in the state with an empty list of steps, and this is what a zombie is: nothing left to do, but still noted, since somebody may ask. [The next problem](sys-zombies) is about them.

For a program without `wait` there is a second way that needs no search. The outputs of a program that begins with a `fork` are all ways to mix a text of the parent with a text of the child, keeping the order inside each. The tests use it as a check.

The most common mistake with `fork` in C is to forget the `exit` in the child. Then the child runs the code that was meant for the parent. In a loop of ten forks that gives not ten children but $2^{10} - 1$.

## Afterwards

<details>
<summary>How many processes does a program with n bare forks in a row have, and why?</summary>

$2^n$. Each process that exists reaches the next `fork` and doubles, the children too.

</details>

<details>
<summary>Which orders between a parent and its child are guaranteed?</summary>

Everything before the `fork` comes before the child. The end of the child comes before the return of the `wait` that collects it. Nothing else, on any machine.

</details>

<details>
<summary>Why is a program that prints the right text a hundred times not proven right?</summary>

The scheduler often takes the same order. The others are allowed too, and they come under load, on another machine, or after an update.

</details>
