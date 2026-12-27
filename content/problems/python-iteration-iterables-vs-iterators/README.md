---
name: python-iteration-iterables-vs-iterators
title: Once, or as often as you like
tags: [python, iteration]
difficulty: Beginner
---

## Statement

You can walk through a list as often as you like. An open file, a `zip` or a generator can be walked through *once*. The second time there is nothing, and no error tells you so. A function that goes over its input twice works in every test with a list and returns nonsense for a file.

Things of the first kind are *iterable*: they hand out a new walker, an *iterator*, whenever somebody starts a loop. Things of the second kind are iterators themselves. You can tell them apart: `iter(x)` returns a new walker for a list, and `x` itself for an iterator.

Write two functions.

`is_used_up_by_a_loop(items)` returns `True` if one can walk through `items` only once.

`shares(numbers)` returns a list with the share of each number in the sum of all. This takes two walks: one for the sum, and one to divide. The function has to work for anything that one can walk through, also for what is used up after the first time.

### Example

```python
print(is_used_up_by_a_loop([1, 2, 3]), is_used_up_by_a_loop(range(3)))
print(is_used_up_by_a_loop(zip([1], [2])), is_used_up_by_a_loop(iter([1, 2])))

measured = (float(line) for line in ["2", "5", "1"])
print(shares(measured))
```

```text output
False False
True True
[0.25, 0.625, 0.125]
```

### Rules

- `is_used_up_by_a_loop` takes nothing out of `items`: afterwards, a walk still finds everything.
- The numbers are above 0. Without any numbers, `shares` returns an empty list.

### Hints

<details>
<summary>Hint 1: ask who comes back</summary>

Call `iter(items)` and compare what comes back with `items`. Which kind of comparison is it: equal, or the same object?

</details>

<details>
<summary>Hint 2: two walks through something that allows one</summary>

You have to keep the numbers somewhere during the first walk. What is the simplest place?

</details>

## Theory

### What a for loop does

`for x in items` calls `iter(items)` once to get a walker, and then `next(walker)` again and again until the walker says that there is no more. A list makes a new walker each time, which starts at the beginning and remembers only its place.

An iterator returns itself from `iter`. This is on purpose: it means that you can use a walker in a loop as well. After the loop it stands at the end, and there is no way back.

### Which is which

Lists, tuples, texts, dicts, sets, `range` and arrays can be walked through again. Files, generators, `map`, `filter`, `zip`, `enumerate` and `csv.reader` cannot. `range(10**9)` is no iterator although it stores nothing: it computes its numbers for each new walker.

## Explanation

`iter(items) is items` is the whole test. Taking an item out to see what happens would change what is being asked about.

`list(numbers)` at the beginning makes the function safe. For a list it costs a copy. If that matters, one can write `if iter(numbers) is numbers`, but it rarely does.

The mistake shows up in real programs as a mean of nothing, a second epoch without data, or a `len()` that does not exist. PyTorch makes it hard to run into: a `DataLoader` is an iterable, so that each epoch gets a new walker.

## Afterwards

<details>
<summary>What does `iter(x)` return for a list, and what for a generator?</summary>

For a list, a new walker that starts at the beginning. For a generator, the generator itself.

</details>

<details>
<summary>A function computes a mean and then subtracts it, and returns an empty list for some inputs. What happened?</summary>

The input was an iterator, such as a file or a generator. The first walk used it up, and the second one found nothing.

</details>
