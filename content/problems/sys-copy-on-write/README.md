---
name: sys-copy-on-write
title: A copy that costs nothing until you write (copy on write)
tags: [virtual memory, fork, reference counting]
difficulty: Intermediate
---

## Statement

`fork` gives the child a copy of all the memory of its parent, 10 GB if it has 10 GB, and it returns after a moment. Nothing was copied. Both processes look at the same pages, which are locked for writing. Whoever writes first gets a copy of that single page, and only then.

You write this memory, `Memory(frames)`. The real memory has a fixed number of *frames*, and each holds one page. A page has one value here, which can be anything.

- `start(values)` makes a new process whose pages 0, 1, 2, … hold these values, each in a frame of its own, and returns its number: 0 for the first process, then 1, and so on.
- `fork(pid)` makes a new process that sees the same values, and returns its number. No frame is used for that.
- `read(pid, page)` returns the value.
- `write(pid, page, value)` changes it for this process alone. If another process still uses the frame, the page moves to a free one first.
- `exit(pid)`: the process ends. A frame that no process uses is free again.
- `used` is the number of frames in use, and `copies` counts how many pages were moved to a frame of their own so far.

### Example

A server with 1,000 pages starts 50 children. Each of them writes to 3 pages. With real copies they would need 51,000 frames.

```python
memory = Memory(1200)
server = memory.start(["data"] * 1000)
children = [memory.fork(server) for _ in range(50)]
print(memory.used, "frames for 51 processes")
for child in children:
    for page in range(3):
        memory.write(child, page, f"mine {child}")
print(memory.used, memory.copies, memory.read(server, 0))

memory.write(server, 0, "new")
print(memory.used, memory.copies)
```

```text output
1000 frames for 51 processes
1150 150 data
1150 150
```

The last write needs no copy: all 50 children have left page 0 of the server, so it is the only one that still uses this frame.

### Rules

- If a frame is needed and none is free, `start` or `write` raises a `MemoryError`, and nothing has changed: a process that could not be started does not exist, and gets no number.
- A write to a frame that only this process uses changes the value in place. It is no copy.
- `write` moves a page even if the new value is equal to the old one. The kernel does not compare.
- A process can be forked again and again, also a child. After `exit` nobody uses its number any more, and it is not given a second time.
- `read` and `write` get only pages that the process has. The list `values` is not kept: whoever changes it afterwards does not change the memory. It can be empty.

### Hints

<details>
<summary>Hint 1: two levels</summary>

A process has a list: which frame belongs to page 0, to page 1, and so on. The frames hold the values. If two processes have the same number in their lists, they share the frame.

</details>

<details>
<summary>Hint 2: when may you write in place?</summary>

You have to know how many processes use a frame, without asking all of them. Keep a count for each frame. Which operations change it, and by how much?

</details>

## Explanation

The count for each frame is all that is needed. `fork` adds one to each frame of the parent, `exit` takes one away, and a write to a shared frame takes one from the old frame and starts the new one with one. At a count of 1 a write needs no copy, whoever is left: it can be the parent or the child.

In a real kernel, `fork` also sets both page tables to "read only". The next write then causes a fault, and the kernel looks at the count: more than one, so it copies the page, and otherwise it only allows writing again. The program notices nothing except the time. A `fork` is still not free, since the tables themselves have to be copied. The larger the process, the longer that takes.

The surprise is the place where the memory runs out. A `fork` of a large process works on a machine that could never hold two copies. The error comes later, at a harmless `x = 1`, and there is no way to report an error for an assignment. Linux then ends a process, and not always the one that wrote. Database servers that write a snapshot from a forked child know this problem: while the child writes the snapshot, each page that the parent changes is copied, and in the worst case the memory doubles.

The same idea is found wherever copies are cheap and changes are rare: file systems with snapshots, strings in some languages, and arrays in pandas since version 3.

## Afterwards

<details>
<summary>What does fork copy, if not the memory?</summary>

The page tables, which afterwards point to the same frames, and lock them for writing in both processes.

</details>

<details>
<summary>How does the kernel know at a write whether it has to copy?</summary>

By the number of users of the frame. If there is more than one, the writer gets a copy. If it is the only one, writing is allowed again.

</details>

<details>
<summary>Why can an assignment to a variable fail for lack of memory after a fork?</summary>

The frame for the copy is taken at the first write, and by then none may be free. The kernel had promised more memory than there is.

</details>
