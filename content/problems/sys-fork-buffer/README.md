---
name: sys-fork-buffer
title: Printed once, and twice in the file (buffers and fork)
tags: [input and output, buffering, fork]
difficulty: Intermediate
---

## Statement

A program prints `start`, forks, and each of the two processes prints one more line. On the screen there are three lines. If the same program writes into a file, `start` stands there twice. The cause is the buffer of `printf`: it collects text in the memory of the process and calls `write` only now and then. `fork` copies the memory, and with it the text that is still waiting.

You simulate this. A program is a list of steps:

| step | in C |
| --- | --- |
| `("print", text)` | `printf(text)`: the text goes into the buffer |
| `("flush",)` | `fflush(stdout)`: what is in the buffer is written |
| `("fork", child)` | `if (fork() == 0) { child }`, and the child goes on behind it like the parent |
| `("exit",)` | `exit(0)`: the buffer is written, and the process ends |
| `("_exit",)` | `_exit(0)`: the process ends at once, and nobody looks at the buffer |

Write `writes(program, mode, size=4096)`. It returns the list of the texts that are given to `write`, one entry for each call, in their order. The `mode` says when the buffer is written:

- `"none"`: each text at once, as for `stderr`.
- `"line"`: after each `print`, everything up to the last newline in the buffer, as on a terminal.
- `"full"`: only when the buffer is full, as for a file or a pipe. As soon as `size` characters are in it, the first `size` of them are written.

### Example

The same program three times. In the last run there is a `flush` before the `fork`.

```python
program = [("print", "start\n"), ("fork", []), ("print", "work\n")]
print(writes(program, "line"))
print(writes(program, "full"))
print(writes([program[0], ("flush",), *program[1:]], "full"))

loop = [("print", "hello ")] + [("fork", [])] * 5
print("".join(writes(loop, "full")).count("hello"))
```

```text output
['start\n', 'work\n', 'work\n']
['start\nwork\n', 'start\nwork\n']
['start\n', 'work\n', 'work\n']
32
```

### Rules

- A child runs at once, from its `fork` to its end, and only then the parent goes on. So the order is fixed.
- When a process has no steps left, it ends like with `exit`, as if `main` returned.
- A `write` is never called for an empty text. So a `flush` of an empty buffer adds nothing.
- One `print` can lead to several calls with `"full"`: with `size=4` and an empty buffer, `"abcdefghij"` gives `"abcd"` and `"efgh"`, and `"ij"` waits. With `"line"` there is one call at most for each `print`, with all complete lines in one text, and `size` has no effect.
- The steps in `child` can contain further forks. The program is not changed.

### Hints

<details>
<summary>Hint 1: whose buffer is it?</summary>

Each process has its own buffer, and a child begins with a copy of that of its parent. If the buffer is a string and an argument of a function that runs one process, the copy comes for free.

</details>

<details>
<summary>Hint 2: what does the child still have to do?</summary>

The steps in `child`, and then everything that comes behind the `fork`. That is again a program with a buffer, so the same function can run it.

</details>

## Explanation

Nothing is printed twice by mistake. Each process writes its own buffer, and after the `fork` there are two of them with the same text. With `"line"` the buffer is empty at the `fork`, because `start` ended with a newline. That is why the program looks right on the screen and wrong in the file, and why the mistake is so hard to believe the first time.

There are two repairs. Flush before each `fork`, so that there is nothing to copy. Or end the child with `_exit`, which throws the copied text away, together with everything that the child has printed itself and not flushed.

The loop in the example prints `hello` once and gets 32 copies: each of the five forks doubles the number of processes that carry the text.

The same buffer explains another surprise. If a program crashes, its last lines are missing in the log, although they stood before the crash in the source. The text was in the buffer, and the crash did not write it. When you look for such a crash, print to `stderr`, which has no buffer.

In Python, `os.fork` behaves the same way, since `sys.stdout` has a buffer of its own.

## Afterwards

<details>
<summary>Why does text from before a fork appear twice in a file and once on the terminal?</summary>

On a terminal each line is written at once, so the buffer is empty at the `fork`. For a file it is still in the buffer, the child gets a copy, and both processes write theirs at the end.

</details>

<details>
<summary>What is the difference between exit and _exit?</summary>

`exit` writes the buffers and runs the functions that were registered for the end. `_exit` ends the process at once, and what was in the buffers is lost.

</details>

<details>
<summary>A program crashes and its last output is missing in the log. Where was it?</summary>

In the buffer of the process. A crash ends the process without writing it.

</details>
