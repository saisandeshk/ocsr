---
name: perf-memory-optimization
title: Tensors that never meet can share their place
tags: [performance, memory]
difficulty: Advanced
---

## Statement

If the steps of a network are known before it runs, so is the life of each of its tensors: the line that makes it, and [the last line that reads it](mlc-numpy-interpreter-tensor-ir). Then nobody has to ask for memory while the network runs. One block is taken at the start, and each tensor gets a fixed place in it. Two tensors that live at the same time need places that do not overlap. Two that never meet can have the same one.

A tensor is a tuple `(name, size, first, last)`: its size in bytes, and the first and the last line in which it is there, both included. Write two functions.

`plan(tensors)` returns the pair of a dictionary, name to first byte, and the size of the whole block. It goes about it like this:

1. Take the largest tensor first. Of equal ones, take the one whose first line comes earlier, and then the one whose name comes first in the alphabet.
2. Give it the lowest first byte at which it overlaps with none of those that have a place already *and* live at the same time as it does.

`most_alive(tensors)` returns the largest number of bytes that are there in any one line. No plan can need less.

### Example

Two layers with a shortcut around them. With a place of its own for each tensor, the block would have 1,500 bytes.

```python
tensors = [("h1", 400, 0, 1), ("a1", 400, 1, 2), ("h2", 400, 2, 3),
           ("skip", 100, 1, 4), ("y", 200, 4, 4)]
places, size = plan(tensors)
print(places)
print(size, most_alive(tensors), sum(t[1] for t in tensors))
```

```text output
{'h1': 0, 'a1': 400, 'h2': 0, 'y': 0, 'skip': 800}
900 900 1500
```

`h1`, `h2` and `y` take turns at byte 0. `skip` lives beside `a1` and `h2`, so it has to stand behind both.

### Rules

- Two tensors live at the same time if they share at least one line. One that ends in line 3 and one that begins in line 3 do.
- A gap between two others is used if the tensor fits into it.
- Sizes are whole numbers above 0, and names differ. Without tensors, the block has the size 0.

### Hints

<details>
<summary>Hint 1: who is in the way?</summary>

Only those that live at the same time. Go through them from the lowest first byte to the highest. Either the tensor fits before the next one, or it has to go behind it.

</details>

<details>
<summary>Hint 2: two that overlap in the block</summary>

Those in the way may lie over each other, since they need not live at the same time as one another. So keep the *largest* end that you have passed, and not the last one.

</details>

<details>
<summary>Hint 3: at which line is it worst?</summary>

The number of bytes only grows in lines in which a tensor begins. Those are the ones to look at.

</details>

## Theory

### The bound, and whether it can be reached

In every line, the tensors that are there have to stand side by side. So the block is at least as large as the sum of their sizes, for the worst line. The example reaches this bound. It cannot always be reached: tensors do not move, and one with a long life may stand in the middle of the only gap that somebody else would need. To find the smallest block is a hard problem in general. No method is known that is quick and always right.

### Why the largest first?

A small tensor that is put down early can cut the space in two, and then the large one fits on neither side. If the large ones have their places, the small ones still fit into the gaps. This is no guarantee: with five or six tensors of random lives, the block can come out half as large again as the bound.

## Explanation

Inside the loop, `at` is the lowest place that is still possible. Whoever lives at the same time and begins far enough behind it leaves room, and the search ends. Whoever does not moves `at` to its end, if that is further than before.

Compilers for phones and small devices plan their memory in this way, and TensorFlow Lite goes by the size as well. There it also saves the time for asking for memory, and it says before the start whether a network fits. PyTorch in its usual mode knows no future. Its allocator keeps freed pieces and gives them to the next tensor of a suitable size, and over a long training the block can fall into gaps that fit nobody. This is called *fragmentation*.

For training, the plan has more to do: results of the way there have to wait for the way back, and long lives overlap with nearly everything.

## Afterwards

<details>
<summary>When may two tensors have the same place in memory?</summary>

If there is no line in which both are there. The life of a tensor goes from the line that makes it to the last line that reads it.

</details>

<details>
<summary>What is the least memory that any plan needs?</summary>

The sum of the sizes of all tensors that are there at the same time, in the worst line. It cannot always be reached, because tensors do not move.

</details>
