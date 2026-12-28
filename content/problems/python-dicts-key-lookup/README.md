---
name: python-dicts-key-lookup
title: Different values, one key (1, 1.0 and True)
tags: [python, dictionaries, hashing]
difficulty: Intermediate
---

## Statement

You count how often each value stands in a column, with a dictionary. The column was typed by people, so it holds `1`, `1.0` and `True`. The dictionary says: one value, three times. And for five cells with `nan` it says: five values, once each. Both follow from the rule by which a dictionary decides whether it has a key already.

It compares the *hashes* first. If they are equal, it looks whether both are the same object, and if not, whether they are equal with `==`.

Write two functions.

- `same_key(a, b)` says whether a dictionary takes `a` and `b` for the same key. Do not build a dictionary or a set for it. Write down the rule.
- `count_values(values)` counts what a person would count. Two values are the same only if they have the same type and are equal, and all `nan` are one value. It returns a list of pairs `(value, count)`, in the order in which the values first appear, each with the value that came first.

### Example

```python
nan = float("nan")
column = [1, 1.0, True, "1", nan, float("nan"), 1]
print({value: column.count(value) for value in column})
print(count_values(column))
print(same_key(1, True), same_key(1, "1"))
print(same_key(nan, nan), same_key(nan, float("nan")))
```

```text output
{1: 4, '1': 1, nan: 1, nan: 1}
[(1, 2), (1.0, 1), (True, 1), ('1', 1), (nan, 2)]
True False
True False
```

### Rules

- `values` holds plain values: numbers, texts, truth values and `None`. A `nan` is always a `float`.
- `same_key` works for all objects that can be a key, also for those of your own classes. It returns `True` or `False`.
- `values` is not changed.

### Hints

<details>
<summary>Hint 1: a value that is not equal to itself</summary>

`nan == nan` is `False`, for the same object as well. How do you recognize a `nan` with nothing but a comparison? And why can a dictionary find it again if you look it up with the very same object?

</details>

<details>
<summary>Hint 2: a key that says more</summary>

For counting, you can still use a dictionary, if its keys are not the values themselves. What do you have to put into a tuple so that `1` and `True` differ? What do you put in for `nan`?

</details>

## Theory

### Why equal numbers must have equal hashes

`1 == 1.0` is `True`. If their hashes were different, a dictionary would look for them in two different places, and equal keys would give two entries. So Python takes care that numbers of all types have the same hash if they are equal: `hash(1)`, `hash(1.0)`, `hash(True)` and `hash(Fraction(1, 1))` are all 1.

The other direction does not hold. There are more values than hashes, so different ones can share a hash. In CPython, `hash(-1)` and `hash(-2)` are both -2. That is why the comparison with `==` has to follow.

### Why the same object counts without a comparison

Identity is asked first because it is quick: most look-ups find the very object that was put in. For `nan` it has a side effect. `d[nan]` finds the entry if you use the same object, and does not if you compute a new `nan`.

## Explanation

If two values are the same key, the dictionary keeps the *first key* and the *last value*: `{1: "a", True: "b"}` is `{1: "b"}`. So one entry is lost, and the key that remains looks right.

This happens in practice when keys come from different sources: a number of a customer that is `7` in one table and `7.0` in the other. Here it helps that both are the same key. If a third table says `"7"`, nothing is found, without any error. Bring keys into one form where they enter the program.

`value != value` is true for `nan` and for nothing else among plain values. `math.isnan` does the same, but raises an error for a text.

pandas makes its own rules. In `value_counts` and `groupby`, all `nan` are one value, and are left out unless you say `dropna=False`.

## Afterwards

<details>
<summary>What is <code>{1: "a", 1.0: "b", True: "c"}</code>?</summary>

`{1: "c"}`. All three are the same key. The first key stays, and the last value.

</details>

<details>
<summary>When does a dictionary take two objects for the same key?</summary>

If their hashes are equal, and they are the same object or equal with `==`.

</details>

<details>
<summary>Why does a set of five computed <code>nan</code> have five elements?</summary>

A `nan` is not equal to anything, not even to another `nan`. Only the very same object would be recognized.

</details>
