---
name: numpy-binary-search-bins
title: What was known at that moment? (the last value before, with searchsorted)
tags: [numpy, sorting, time-series]
difficulty: Intermediate
---

## Statement

A shop changes the price of a product now and then, and keeps a list of the changes. For each of a million orders one needs the price that was valid at that moment. A model that predicts a failure from measurements has the same question: which value was the *last one known* when the prediction was made? If one takes the closest one, it can come from the future. The model then looks brilliant in the test and fails in use.

Between two changes, a price holds. So the moments of the changes cut time into drawers of different lengths, and for each order one looks for its drawer. The list is sorted, and `np.searchsorted` finds the place of each order in it, for all of them at once.

Write two functions. `times`, $(K,)$, is ascending, and `values`, $(K,)$, holds what was known from each of these times on. `moments`, $(N,)$, can be in any order.

- `last_index(times, moments)` returns, for each moment, the number of the last entry of `times` that is not later than the moment, and -1 if there is none.
- `as_of(times, values, moments, max_age)` returns the value that was known at each moment, as floats, and `nan` where there was none or where it was older than `max_age`.

### Example

```python
times = np.array([10, 20, 20, 50])
price = np.array([1.0, 2.0, 2.5, 9.0])
moments = np.array([55, 5, 20, 19, 49, 10])
i = last_index(times, moments)
print(i)
print("careless:", price[i])
print("right:   ", as_of(times, price, moments, max_age=25))
```

```text output
[ 3 -1  2  0  2  0]
careless: [9.  9.  2.5 1.  2.5 1. ]
right:    [9.  nan 2.5 1.  nan 1. ]
```

### Rules

- A value counts as known from its own time on, so at exactly this moment it is known already. If several entries have the same time, the last one of them counts.
- A value whose age is exactly `max_age` can still be used.
- No loop over the moments. For a million of them and a million entries, about a second at most.

### Hints

<details>
<summary>Hint 1: which side?</summary>

`np.searchsorted(times, m, side="right")` counts how many entries are not later than `m`. What is the number of the last one of these?

</details>

<details>
<summary>Hint 2: first look up, then cross out</summary>

Look up the value for each moment, also where there is none, and put `nan` there with `np.where` afterwards. The condition needs the index and the age.

</details>

## Theory

### The index -1

The moment 5 lies before the first entry, so its index is -1. For NumPy, `price[-1]` is no error. It is the *last* price of all, 9.0, that nobody could know at that time. This is the worst value that one could put there: from the future, and without a word.

### Left or right

With `side="right"`, an entry at exactly this moment counts as known. With `side="left"` it does not. Both can be right. A price that is changed at 20 holds for an order at 20. A measurement at 20 was perhaps written down a second later than the prediction that was made at 20, and then it must not be used. In data with whole seconds or whole days, equal times are frequent, and the choice changes the result.

### Why it is fast

Each search halves the list until one place is left: 20 steps for a million entries. Going through the list for each moment would be a million steps.

## Explanation

In pandas this is `merge_asof`, with `tolerance` for the age and `allow_exact_matches` for the side. Databases that keep features for models call it a *point-in-time join*, and it is the main thing that they are there for: the same features in training as in use, and none of them from the future.

The limit for the age has a reason, too. A sensor that has been silent for a week still has a last value. Without a limit, it is taken for the truth of today.

Drawers of different widths come up in many other places. To draw a random word with given probabilities, one adds them up and looks for the drawer in which a random number falls. The same search finds the grade for a number of points. For drawers of equal width, a division is enough, and nobody has to search.

## Afterwards

<details>
<summary>For each event, one needs the last value that was known before it. How does one find it for a million events?</summary>

With np.searchsorted on the sorted times. It returns how many times are not later than the event, and one less is the index.

</details>

<details>
<summary>What goes wrong if there was no value yet at that moment?</summary>

The index is -1, and in NumPy that is the last element: a value from the future. It has to be replaced by a gap.

</details>
