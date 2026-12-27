---
name: python-iteration-iter-next-stopiteration
title: What a for loop cannot do
tags: [python, iteration]
difficulty: Intermediate
---

## Statement

A `for` loop walks through one thing at a fixed pace, one item in each round. Sometimes you need two walkers at once, and in each round only one of them moves. Then you take over the steps yourself, with the two functions that every `for` loop uses inside:

- `iter(items)` gives you a walker,
- `next(walker)` returns the next item, or raises `StopIteration` when there is none.

Take two streams of numbers that are both sorted already, such as two log files with times. Write `merge(a, b)`, which returns one sorted list with all items of both. Look at the next item of each stream, take the smaller one, and move on only in the stream from which you took it.

```text
a:  1  4  9            take 1, move on in a
b:  2  3  10           then 2, then 3, then 4, ...
```

### Example

```python
print(merge([1, 4, 9], [2, 3, 10]))
print(merge(iter([1, 1]), (n for n in (1, 5))))
```

```text output
[1, 2, 3, 4, 9, 10]
[1, 1, 1, 5]
```

### Rules

- `a` and `b` can be anything that one can walk through, also things that have no length and no `[i]`.
- If both next items are equal, take the one from `a` first.
- An item can be anything that can be compared with `<`. Do not use `sorted` or `heapq.merge`.

### Hints

<details>
<summary>Hint 1: an item in the hand</summary>

To compare the two next items, you have to take both out of their streams first. Keep one from each in your hand. After you have put one of them into the result, replace it with the next one of its stream.

</details>

<details>
<summary>Hint 2: when a stream ends</summary>

`next(walker, END)` returns `END` in place of the error. What can `END` be, so that no real item is ever mistaken for it?

</details>

<details>
<summary>Hint 3: the rest</summary>

When one stream is at its end, everything that is left in the other one can go into the result as it is. Do not forget the item in your hand.

</details>

## Theory

### A for loop, taken apart

```python
walker = iter(items)
while True:
    try:
        item = next(walker)
    except StopIteration:
        break
    ...            # the body of the loop
```

This is all that `for item in items` does. `StopIteration` is an exception, but here it is no mistake: it is the way in which a walker says that it is done. A return value could not say it, because every value might be a real item.

### Why merging

Merging two sorted streams takes one look at each item, and only two items have to be in memory. This is how sorting works for data that do not fit into memory: sort pieces, write each to a file, and merge the files. *Merge sort* does the same with parts of a list. The tool that joins two sorted tables in a database works in this way as well.

## Explanation

`END = object()` makes an object that is equal to nothing but itself. With `None` as the sign for the end, a stream that contains `None` would seem to stop there. Mostly nobody notices until the first real `None` comes along.

The comparison is `y < x`, take from `b`, otherwise from `a`. So equal items come from `a` first, and the merge is *stable*: things that count as equal keep their order. Merge sort relies on it.

After the loop, `[x, *a]` collects the item in the hand and the rest of the walker at once. Walkers can be used in a `*` like any other iterable.

`heapq.merge(a, b, …)` does this for any number of streams and returns a generator, so that even the result need not fit into memory.

## Afterwards

<details>
<summary>What does a `for` loop do with `iter` and `next`?</summary>

It calls `iter` once to get a walker, and then `next` in each round, until `StopIteration` comes.

</details>

<details>
<summary>Why is `None` a bad sign for "there are no more items"?</summary>

`None` can be a real item. An object made for this purpose, `END = object()`, is equal to nothing else.

</details>

<details>
<summary>How much memory does merging two sorted files take?</summary>

Two lines, one from each file, however long the files are.

</details>
