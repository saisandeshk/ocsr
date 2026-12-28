---
name: python-names-mutation
title: Change it, or make a new one
tags: [python, mutation, functions]
difficulty: Beginner
---

## Statement

There are two ways for a function to work on a list. It can change the list that it was given, or leave it alone and return a new one. Python has both for sorting: `values.sort()` changes the list and returns `None`, and `sorted(values)` returns a new list. Who mixes them up loses data or wonders why nothing happens.

Write both kinds for another task: to center a list of numbers, so that its mean is 0.

- `centered(values)` returns a new list with the mean subtracted from every number, and does not touch `values`.
- `center(values)` changes the list `values` itself, and returns `None`.

### Example

The second name, `same`, shows what happened. It sees a change of the list, and it would not see a new one.

```python
values = [2.0, 4.0, 9.0]
same = values
print(centered(values), values)
print(center(values), values, same)
```

```text output
[-3.0, -1.0, 4.0] [2.0, 4.0, 9.0]
None [-3.0, -1.0, 4.0] [-3.0, -1.0, 4.0]
```

### Rules

- After `center(values)`, every other name for this list sees the new numbers.
- An empty list has no mean. `centered([])` returns an empty list, and `center` leaves an empty list as it is.
- `centered` never returns the list that it was given, not even if the mean is 0 already.

### Hints

<details>
<summary>Hint 1: a line that does nothing</summary>

Inside of `center`, `values = [v - mean for v in values]` makes a new list and ties the name `values` to it. Who else knows about this name?

</details>

<details>
<summary>Hint 2: writing into the list</summary>

`values[i] = x` changes what stands at a place. `values[:] = new` replaces the whole content at once. In both cases the list stays the same object.

</details>

<details>
<summary>Hint 3: when do you compute the mean?</summary>

If you change the numbers one after the other and ask for the mean each time, what do you get at the second one?

</details>

## Theory

### A name on the left, or a place

What stands left of the `=` decides everything.

`values = …` with a plain name ties this name to something. The names of a function belong to the function, so nobody outside notices.

`values[0] = …`, `values[:] = …`, and calls such as `values.append(…)` go to the object that the name leads to and change it. Everybody who has a label on this object sees it.

### Why return None?

`list.sort`, `list.append`, `random.shuffle` and most other functions that change something return `None`. This is a convention: it tells the reader that the result is the change. A function that changes *and* returns the list invites a mistake, `b = center(a)`, after which `a` and `b` are the same list and somebody believes that the old one still exists.

## Explanation

The solution for `center` builds on the other one: `values[:] = centered(values)`. The right side is computed completely before anything is written, so the mean is the one of the old numbers.

The version with `values = …` is one of the most frequent mistakes there are. It runs without an error, and inside the function, a `print` even shows the right numbers.

Which of the two should you write? If nothing speaks against it, the one that returns something new. It can be tested in one line, and it cannot surprise anybody. Changing in place pays when the data are large. PyTorch marks such functions with an underscore: `x.add(1)` returns a new tensor, and `x.add_(1)` changes `x`.

## Afterwards

<details>
<summary>A function does `values = [v * 2 for v in values]` and returns nothing. What does the caller notice?</summary>

Nothing. The name inside the function is tied to a new list, and the old one stays as it was. `values[:] = …` would have changed it.

</details>

<details>
<summary>What does `numbers = numbers.sort()` do?</summary>

It sorts the list and then ties `numbers` to `None`, because `sort` returns nothing. The list is lost if no other name leads to it.

</details>

<details>
<summary>What do `x.add(1)` and `x.add_(1)` do in PyTorch?</summary>

The first returns a new tensor. The one with the underscore changes `x` itself.

</details>
