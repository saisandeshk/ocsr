---
name: numpy-conditional-selection
title: Fill the gaps with what came before
tags: [numpy, masks, data-cleaning]
difficulty: Intermediate
---

## Statement

A thermometer reports once a minute, and now and then a value is missing. For many purposes, the last known value is the best guess: it was 21.5 degrees a minute ago, and it will still be about that.

```text
x        21.5    nan    nan   22.0    nan   21.0
filled   21.5   21.5   21.5   22.0   22.0   21.0
```

It looks as if one had to go through the numbers one by one and carry the last one along. Write it without a loop.

`forward_fill(x, limit=None)` takes $(N,)$ and returns a new array in which each `nan` is replaced by the last number before it. With a `limit`, a number is carried on at most that many places: a value from an hour ago says nothing any more. Whatever cannot be filled stays `nan`, such as the gaps at the very beginning.

### Example

```python
nan = np.nan
x = np.array([nan, 21.5, nan, nan, nan, 22.0, nan])
print(forward_fill(x))
print(forward_fill(x, limit=2))
```

```text output
[ nan 21.5 21.5 21.5 21.5 22.  22. ]
[ nan 21.5 21.5 21.5  nan 22.  22. ]
```

### Rules

- `limit` is at least 0. With 0, nothing is filled.
- `x` is not changed.

### Hints

<details>
<summary>Hint 1: carry places, not values</summary>

The value that belongs to place $i$ stands at the last place with a number, up to $i$. If you know this place for every $i$, a single index does the rest: `x[last]`.

</details>

<details>
<summary>Hint 2: the last place so far</summary>

Write down for every place its own index if there is a number, and 0 if not. What does the running maximum, `np.maximum.accumulate`, make of this?

</details>

<details>
<summary>Hint 3: how old is it?</summary>

The distance from a place to its source is `np.arange(N) - last`. Where is it larger than the limit?

</details>

## Theory

### A maximum that carries on

Take the places 1 and 5 as the ones with numbers:

```text
place              0  1  2  3  4  5  6
own index or 0     0  1  0  0  0  5  0
running maximum    0  1  1  1  1  5  5
```

Indexes grow from left to right, so the largest one so far is also the *latest* one. This turns "the last one that fits" into a maximum, and for that there is a fast function. The trick is worth remembering. It works wherever something is carried on until something new comes: prices, states, the last customer number in a table with blank cells.

### Never look ahead

Filling from the front uses only what was known at the time. Filling from the back, or drawing a line between the neighbors, uses the future. For a chart that is fine. For training a model that is to predict, it is a mistake that makes the results look excellent and the model useless.

## Explanation

At the beginning, before the first number, `last` is 0, and `x[0]` is `nan` itself. So these places stay `nan` without a special case.

With a limit, `np.where(age > limit, nan, filled)` puts the gaps back. Where a number stands, the age is 0, and it stays under every limit. For the places at the front, the age is measured from place 0 and may be large, but there is nothing to lose there.

In pandas this is `series.ffill(limit=2)`, for a table column by column. After a `groupby`, it does not carry the value of one sensor over to the next, which is the mistake that people make with the plain version.

## Afterwards

<details>
<summary>How can you carry the last valid value on without a loop?</summary>

Write the index of each valid place and 0 elsewhere, take the running maximum, and use the result as an index.

</details>

<details>
<summary>Why should you not fill gaps from the back before you train a model on time series?</summary>

The value comes from the future. The model learns from something that it will not know when it is used.

</details>
