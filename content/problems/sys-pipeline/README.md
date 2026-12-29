---
name: sys-pipeline
title: What the shell does for a pipe (dup2 and close)
tags: [processes, file descriptors, shell]
difficulty: Intermediate
---

## Statement

In `cat log | grep error | sort`, none of the three programs knows that the others exist. Each reads from descriptor 0 and writes to descriptor 1. The shell has arranged what these numbers mean before the programs start. If it forgets to close one single descriptor, `sort` waits forever for an end that never comes.

A *descriptor* is a small number, and each process has a table that says which open file it stands for. Several numbers, also in several processes, can stand for the same open file. The kernel counts them in `file.refs`, and at 0 the file is closed. A pipe is a pair of open files. Who reads from it sees the end only when nobody has the end for writing open any more.

`File(name)` is given, with `refs` 0 at the beginning. Write the class `Table(limit=1024)`, with the dictionary `files` from descriptors to files:

- `open(file)` gives the file the lowest free number, and returns it.
- `close(fd)` frees the number.
- `dup2(old, new)` makes `new` stand for the same file as `old`. If `new` was open, it is closed first.
- `fork()` returns the table of a new child, a copy that stands for the same files.

Then write `pipeline(shell, n)`. It starts `n` programs in a row and returns their tables. The first one reads what the shell reads, the last one writes where the shell writes, and between two neighbors there is a pipe.

### Example

Three programs. Each table has three entries and nothing else.

```python
shell = Table()
for name in ("keyboard", "screen", "screen"):
    shell.open(File(name))
for table in pipeline(shell, 3):
    print({fd: file.name for fd, file in sorted(table.files.items())})
print({fd: (file.name, file.refs) for fd, file in shell.files.items()})
```

```text output
{0: 'keyboard', 1: 'pipe 0 write', 2: 'screen'}
{0: 'pipe 0 read', 1: 'pipe 1 write', 2: 'screen'}
{0: 'pipe 1 read', 1: 'screen', 2: 'screen'}
{0: ('keyboard', 2), 1: ('screen', 2), 2: ('screen', 4)}
```

### Rules

- Numbers go from 0 to `limit - 1`. If none is free, `open` raises an `OSError`. `close(fd)` and `dup2(old, new)` raise one if `fd` or `old` is not open. `new` is below the limit. `dup2(fd, fd)` does nothing.
- `refs` is always the number of descriptors, in all tables together, that stand for the file. The tables do not change each other otherwise.
- For each pipe `pipeline` makes two new files with the names `"pipe i read"` and `"pipe i write"`, where `i` is 0 for the first pipe. The given function `pipe(i)` returns them.
- The shell has 0, 1 and 2 open when `pipeline` is called, and perhaps more. At the end its table is as it was before.
- Each program gets 0, 1 and 2, and 2 is the shell's 2. Of whatever else the shell has open, the program inherits its copy, but it has no other descriptor for a pipe than 0 and 1.
- During all of this, the shell never has more than three descriptors for pipes open at the same time. Real shells keep to such a bound too, since they can start a hundred programs in one line.
- `n` is at least 1. With 1 there is no pipe.

### Hints

<details>
<summary>Hint 1: count the hands</summary>

After the shell has made a pipe and started the program that writes into it, who has the write end open? Who of them needs it? The answer tells you which `close` is missing.

</details>

<details>
<summary>Hint 2: at which moment is a pipe needed?</summary>

A program can get a pipe only from the table that it copies. So the pipe has to exist in the shell before the `fork`. Which ends of which pipes do you need for program number `i`, and which can the shell close as soon as `i` has started?

</details>

<details>
<summary>Hint 3: the steps of a child</summary>

First `dup2` for 0 and for 1. Then close the numbers from which they were copied, and the end of the new pipe that belongs to the next program.

</details>

## Explanation

The end of a file is no letter that travels through a pipe. The kernel tells the reader "end" if the pipe is empty and no write end is open anywhere. The shell's own copy counts, and so does one that a neighbor has inherited without knowing it. That is why most of the work here consists of closing.

If `pipeline` made all pipes at the beginning, each child would inherit $2(n-1)$ descriptors and would have to close them, about $2n^2$ calls in total. With one pipe at a time there are at most three to close, however long the line is.

After `dup2` the program has the pipe twice, under the old number and under 0 or 1. The old number has to be closed. The original stays valid, since `dup2` does not move anything.

The programs start with this table because `exec` replaces the memory of a process and leaves its descriptors alone. This is the reason why Unix has two calls, `fork` and `exec`, instead of one: between them there is a place where the child can still run the shell's code and arrange its own table. Redirection with `>` uses the same place: open the file, `dup2` to 1, close.

Real programs mark descriptors that a child must not inherit with *close-on-exec*. Then the kernel closes them itself when the new program starts.

## Afterwards

<details>
<summary>When does a program that reads from a pipe see the end?</summary>

When the pipe is empty and the last descriptor for its write end is closed, in all processes together.

</details>

<details>
<summary>A pipeline hangs after all data has been processed. What is the first suspect?</summary>

A write end that is still open somewhere, often in the shell itself or in a neighbor that inherited it.

</details>

<details>
<summary>What does dup2(5, 1) do?</summary>

It closes 1 if it was open, and then lets 1 stand for the same open file as 5. Descriptor 5 stays open.

</details>
