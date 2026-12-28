---
name: systems-perf-vectorize-naive-loop
title: Find the borders, not the numbers
tags: [numpy, vectorization, performance]
difficulty: Intermediate
---

## Statement

A machine reports its state every second: 0 for off, 1 for running, 2 for a fault. For a year that is 31 million numbers, and most of them are the same as the one before. What you want to know is when each state began and how long it lasted:

```text
index    0  1  2  3  4  5  6  7
state    1  1  1  0  0  2  2  1
         |        |     |     |
         run      run   run   run
```

A loop that remembers the last state is the first idea, and takes seconds. Write it without one.

`runs(values)` returns three arrays with one entry for each run of equal numbers: `starts`, the index at which it begins, `lengths`, how many there are, and `kinds`, the number itself.

### Example

```python
state = np.array([1, 1, 1, 0, 0, 2, 2, 1])
for part in runs(state):
    print(part)

starts, lengths, kinds = runs(state)
print("running for", lengths[kinds == 1].max(), "seconds at most")
```

```text output
[0 3 5 7]
[3 2 2 1]
[1 0 2 1]
running for 3 seconds at most
```

### Rules

- No loop and no comprehension: ten million numbers take less than a second.
- `values` has the shape $(N,)$. For an empty array, all three results are empty.

### Hints

<details>
<summary>Hint 1: where does a run begin?</summary>

At every place where a number differs from the one before it. How do you ask this for all places at once? The very first number has nothing before it, and begins a run all the same.

</details>

<details>
<summary>Hint 2: from a mask to places</summary>

`np.flatnonzero(mask)` returns the indexes at which a mask is true.

</details>

<details>
<summary>Hint 3: how long is a run?</summary>

It ends where the next one begins. The last one ends at the end of the array. `np.diff` takes the differences of neighbors, and has an argument that adds something behind the last one.

</details>

## Theory

### Turn the question around

The loop asks at each number: "is this still the same run?" The other question is: "where are the borders?" It has the same answer for all numbers, independently of each other, and so it can be asked for all at once. Everything else follows from the borders.

This works for many problems that look as if one had to go step by step. Where does a word begin? Where a letter follows a blank. Where does a new customer begin in a sorted table? Where the number of the customer changes.

### What stays a loop

If a step really needs the *result* of the step before, there is no such trick. A bank balance that may not fall below 0 is an example. For these, a compiler helps: `numba` turns the Python loop into machine code.

## Explanation

`values[1:] != values[:-1]` is a mask with $N - 1$ entries, for the places 1 to $N - 1$. So 1 is added to the indexes, and a 0 comes in front for the first run.

`np.diff(starts, append=len(values))` gives all lengths at once, including the last.

The empty array needs a look: it has no first run, so the 0 in front would be wrong.

What comes out is *run-length encoding*. Columnar files such as Parquet store columns in this way. A sorted column with a million rows and ten different values takes ten entries.

## Afterwards

<details>
<summary>How do you find all places at which an array changes its value?</summary>

`np.flatnonzero(a[1:] != a[:-1]) + 1`

</details>

<details>
<summary>When can a loop not be replaced by operations on whole arrays?</summary>

When each step needs the result of the one before, such as a balance that is cut off at 0. A compiler such as numba makes such loops fast.

</details>
