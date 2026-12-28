---
name: math-set-and-function-notation
title: Exactly one answer for each input
tags: [math, functions, sets]
difficulty: Beginner
---

## Statement

A language model reads numbers, not words. A table gives each word its number, and at the end a second table turns the numbers back into words. Both have to be *functions*: every input has exactly one output. A word without a number stops the program. A word with two numbers makes it depend on which one is found first.

In mathematics, a function from a set $A$, its *domain*, to a set $B$ is a set of pairs $(x, y)$ in which every $x \in A$ comes first exactly once. One writes $y = f(x)$.

Write two functions.

`function_faults(pairs, domain)` looks for the inputs that break this. `pairs` is a list of tuples `(input, output)` and `domain` a set. Return the tuple `(missing, ambiguous)` of two sets: the elements of the domain without an output, and those with two or more different ones.

`undo(table)` takes a function as a dict, input to output, and returns the dict that leads from each output back to its input. If two inputs share an output, there is no way back, and it raises a `ValueError`.

### Example

`mat` has no number and `cat` has two. The smaller table below is in order and can be read in both directions.

```python
rows = [("the", 0), ("cat", 1), ("cat", 2), ("sat", 3)]
print(function_faults(rows, {"the", "cat", "sat", "mat"}))
print(undo({"the": 0, "cat": 1, "sat": 3}))
```

```text output
({'mat'}, {'cat'})
{0: 'the', 1: 'cat', 3: 'sat'}
```

### Rules

- The same pair may stand in the list twice. It says the same thing twice and is no fault.
- A pair whose input is not in the domain is ignored.
- Two inputs with the same output are no fault for `function_faults`.
- Nothing that is passed in gets changed.

### Hints

<details>
<summary>Hint 1: collect first, judge later</summary>

Whether an input is ambiguous is known only after the last pair. What would you store for each element of the domain while you go through the list?

</details>

<details>
<summary>Hint 2: different outputs</summary>

A set keeps a value once, however often it is added. How large is the set of outputs of a missing input, and of an ambiguous one?

</details>

<details>
<summary>Hint 3: what gets lost on the way back</summary>

A dict has one entry for each key. If two inputs lead to the same output, how many entries does the reversed dict have?

</details>

## Theory

### The promise is about inputs only

"Exactly one" can fail in two ways: none, or more than one. Both are about inputs. Nothing is said about outputs. Two inputs may share one, as in $x \mapsto x^2$, where $-3$ and $3$ both give 9, and it is still a function.

### When there is a way back

Turn every pair around. The result is a function on the outputs that occur if each of them comes from exactly one input. Such a function is called *injective*, or one-to-one. Squaring is not injective on all numbers. On the numbers from 0 up it is, and the way back is the square root. So whether a function can be undone depends on its domain as much as on its formula.

## Explanation

`{y: x for x, y in table.items()}` runs without any complaint when two inputs share an output. The later one wins, and the earlier one is gone. In a vocabulary, this means a word that the model can read and never write. Comparing the two lengths finds it at once.

Counting the pairs of each input in place of the different outputs is the usual mistake in the first function. Files that were joined often hold the same line twice, and that is harmless.

Ignoring pairs outside the domain has a use of its own: with a smaller domain, one can ask whether a table that is no function as a whole is one on the part that matters.

## Afterwards

<details>
<summary>What makes a table of pairs a function?</summary>

Every element of its domain stands in exactly one pair as the input. Outputs may repeat.

</details>

<details>
<summary>When can a function be undone?</summary>

When no two inputs share an output. Then each output leads back to one input.

</details>

<details>
<summary>What does `{v: k for k, v in d.items()}` do when two keys have the same value?</summary>

It keeps the later key and drops the earlier one in silence. The reversed dict is shorter than the original.

</details>
