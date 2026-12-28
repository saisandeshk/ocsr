---
name: python-iteration-generators-yield
title: One batch at a time
tags: [python, iteration, generators]
difficulty: Beginner
---

## Statement

A model is trained on batches of 32 examples, and the examples come from a file with a billion lines. You cannot read everything first and cut it into pieces afterwards. You need a function that hands out one batch, waits until the next one is wanted, and then goes on reading.

A function with `yield` does this. It is called a *generator*. At each `yield` it hands out a value and stops there. When the next value is asked for, it goes on in the line behind, with all its variables as they were.

Write `batches(items, size, drop_last=False)` as a generator. It hands out lists of `size` items each, in their order. If fewer are left at the end, they make a shorter last batch, unless `drop_last` is true.

### Example

```python
print(list(batches("abcdefg", 3)))
print(list(batches("abcdefg", 3, drop_last=True)))

def endless():
    n = 0
    while True:
        yield n
        n += 1

first = batches(endless(), 4)
print(next(first), next(first))
```

```text output
[['a', 'b', 'c'], ['d', 'e', 'f'], ['g']]
[['a', 'b', 'c'], ['d', 'e', 'f']]
[0, 1, 2, 3] [4, 5, 6, 7]
```

### Rules

- `items` can be anything that one can walk through, also without a length and without an end.
- Read only what is needed: before a batch is handed out, no item behind it has been taken.
- There is never an empty batch.
- Each batch is a list of its own. Whoever keeps the first one finds it unchanged after the second.

### Hints

<details>
<summary>Hint 1: collect and hand out</summary>

Put the items into a list, one after the other. What do you do when it has `size` items, and what comes right after that?

</details>

<details>
<summary>Hint 2: the end</summary>

After the loop, something may be left in the list. When do you hand it out?

</details>

<details>
<summary>Hint 3: whose list is it?</summary>

`batch.clear()` empties the very list that you handed out a moment ago. Whoever has kept it now holds an empty one.

</details>

## Theory

### What happens at a yield

Calling a generator function runs none of its code. It returns a generator, which is a walker. The first `next` starts the function, which runs up to the first `yield`. The value goes out, and the function stands still, with its variables and its place. The next `next` continues from there. When the function ends, the walker raises `StopIteration`.

This also means that a mistake in the arguments shows up late. `batches(items, 0)` seems to work, and only the first `next` finds out.

### Memory instead of time

At no moment does this function hold more than one batch. A list of all batches would hold everything. For a file of 100 gigabytes, this is the difference between a program that runs and one that does not. It is no faster, though: all items are read once in both cases.

## Explanation

`batch = []` after the `yield` ties the name to a new list and leaves the one that was handed out alone.

`if batch and not drop_last` covers both rules about the end: no empty batch, and no short one if they are not wanted.

A short last batch is a real nuisance in training. Its gradient is noisier, and batch normalization fails with a single example. This is why `torch.utils.data.DataLoader` has the same argument, `drop_last`. From Python 3.12 on, `itertools.batched(items, 3)` does the same without it, and hands out tuples.

## Afterwards

<details>
<summary>What does calling a function with `yield` in it do?</summary>

It returns a generator and runs nothing yet. The code runs from one `yield` to the next, each time a value is asked for.

</details>

<details>
<summary>What do you gain by handing out batches with a generator, and what not?</summary>

Memory: only one batch exists at a time. The time for reading everything stays the same.

</details>

<details>
<summary>Why does a data loader offer to drop the last batch?</summary>

It can be much smaller than the others. Its gradient is noisy, and batch normalization cannot work with one example.

</details>
