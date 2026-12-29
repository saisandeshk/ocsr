---
name: sys-zombies
title: Processes that have ended and are still there (zombies)
tags: [processes, fork, wait]
difficulty: Intermediate
---

## Statement

When a process ends, its memory is free, but its number is not. The kernel keeps the number and how the process ended, until the parent asks with `wait`. Until then the child is a *zombie*. A server that starts a child for each request and never asks runs well for hours, and then it cannot start anything any more.

You write this part of a kernel, `Kernel(limit)`. At the beginning there is process 1 alone, which never ends.

- `fork(parent)` returns the number of a new child of `parent`: the next number after the last one that was given, 2 for the first. After `limit` it begins again at 2. Numbers that are in use, by a running process or by a zombie, are skipped. If none is free, it returns −1.
- `exit(pid, code)`: the process ends by itself. Its *status* is the lowest 8 bits of `code`, moved 8 bits to the left.
- `kill(pid, signal)`: the process is ended by a signal, and its status is the number of the signal. If `pid` is a zombie already, nothing happens.
- `wait(pid)`: the process `pid` asks for a child that has ended. It returns `(child, status)` and the child is gone. If it has children but none has ended, it returns `None`. If it has no children, it raises a `ChildProcessError`.
- `zombies()` returns the numbers of all zombies, sorted.

If a process ends, its own children get process 1 as their parent. Process 1 waits all the time, so a child of process 1 that has ended is gone at once.

### Example

A server with room for 100 processes starts a child for each request. The first server never waits. In the end somebody stops it, and look at what happens to its zombies. The second one collects what has ended before each new request.

```python
kernel = Kernel(100)
server, served = kernel.fork(1), 0
while (child := kernel.fork(server)) != -1:
    kernel.exit(child, 0)
    served += 1
print(served, "served,", len(kernel.zombies()), "zombies")
kernel.kill(server, 9)
print(kernel.zombies(), kernel.fork(1))

server = kernel.fork(1)
for request in range(100_000):
    child = kernel.fork(server)
    kernel.exit(child, 256)
    child, status = kernel.wait(server)
print("child", child, "had the status", status)
```

```text output
98 served, 98 zombies
[] 2
child 93 had the status 0
```

The last children all called `exit(256)`, and the status says 0, as if nothing had gone wrong.

### Rules

- If several children have ended, `wait` returns the one that ended first.
- `fork`, `exit` and `wait` are called only for running processes, and `kill` also for zombies. Process 1 can call `fork` and never `exit`, and nobody calls `kill(1, …)` or `wait(1)`.
- If a process ends that has zombies among its children, these are gone at once, since process 1 collects them.
- `code` can be any integer, also a negative one.
- The numbers go around: after 2, 3, 4 were given, a free 3 is not used again before all larger numbers were tried.

### Hints

<details>
<summary>Hint 1: what has to be stored?</summary>

For each number in use: its parent, and its status, or that it is still running. In which order do the ended children have to be found again?

</details>

<details>
<summary>Hint 2: one place for the end</summary>

`exit` and `kill` differ in the status alone. Everything else, the children that are handed on and the question whether the parent is process 1, belongs into one method that both use.

</details>

## Explanation

The number has to stay, because the parent knows its child by it. If the kernel gave it to somebody else, `wait` would tell the story of a stranger, and a `kill` would hit one. The same reason stands behind the way the numbers go around: a number that was free a moment ago is the last to be used again, so that a tool which still remembers it is unlikely to hit the wrong process.

A zombie cannot be killed, since nothing runs that could be ended. Only its parent can remove it, or the end of the parent. That is what the example shows: with the server, all of its zombies disappear.

The status fits both stories into 16 bits. The low 7 bits hold the signal, and 0 there means that the process ended by itself. The code stands in the 8 bits above. So `exit(256)` arrives as 0, and `exit(-1)` as 255. Whoever returns the number of errors as an exit code gets a success with 256 errors.

A real server does not wait before each request. It handles the signal that the kernel sends when a child ends, or it asks with an option that makes `wait` return at once, in a loop until there is none left. [Why a loop is needed](sys-signals) is a problem of its own.

In a container, the program that is started first has the number 1, and the orphans in the container become its children. If it does not wait for them, the zombies stay. That is why container tools offer a tiny `init` program for this place.

## Afterwards

<details>
<summary>What does a zombie still use, and who can remove it?</summary>

Its number and a small record in the kernel, and no memory of its program. Its parent removes it with `wait`, or the end of its parent does.

</details>

<details>
<summary>What happens to the children of a process that ends?</summary>

They go on, with another parent, as a rule process 1, which waits for them when they end.

</details>

<details>
<summary>A program calls exit(256). What does its parent see?</summary>

An exit code of 0, a success. Only the lowest 8 bits are kept.

</details>
