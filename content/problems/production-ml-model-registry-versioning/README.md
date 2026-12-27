---
name: production-ml-model-registry-versioning
title: Which model is live, and which was before?
tags: [deployment, state]
difficulty: Beginner
---

## Statement

It is Friday evening, the new model gives nonsense, and somebody has to put the old one back. Which one was it? If "the model" is a file that is overwritten with each training run, nobody knows. A *registry* keeps every version, never changes one, and has a pointer that says which one is live. To go back is then a matter of moving the pointer.

Write the class `Registry`:

- `add(path, score)` enters a new version and returns its number: 1, 2, 3, …. It does not go live by itself.
- `promote(version)` makes a version live. An unknown one is a `KeyError`.
- `live` is the number of the live version, or `None` if there is none yet.
- `rollback()` makes the version live that was live before, and returns its number. Called again, it goes one further back. If there is none before, raise a `RuntimeError` and leave everything as it is.
- `versions[number]` gives the pair `(path, score)` of a version.

### Example

```python
r = Registry()
for path, score in (("a.pt", 0.81), ("b.pt", 0.84), ("c.pt", 0.79)):
    r.add(path, score)
r.promote(1)
r.promote(2)
r.promote(3)
print(r.live, r.rollback(), r.versions[r.live])
r.promote(3)
print(r.live, r.rollback(), r.rollback())
```

```text output
3 2 ('b.pt', 0.84)
3 2 1
```

### Rules

- "Before" means the order in which versions went live, not the order of their numbers and not their scores.
- After a rollback, the version that was taken down is no longer in the row. A new `promote` goes on from the version that is live now.
- Promoting the version that is already live changes nothing, not even the row.
- An entry never changes. `versions` is a dictionary, and only `add` puts something into it.

### Hints

<details>
<summary>Hint 1: what do you have to remember?</summary>

If you only remember the live version, there is no way back. What do you need to go back twice, or five times?

</details>

<details>
<summary>Hint 2: a stack</summary>

Keep the row of versions that went live in a list. The last one is live. Going back takes the last one off.

</details>

## Theory

### Versions stay, the pointer moves

Two things are often mixed up: *a model* and *the role that it plays*. Version 7 is a file with fixed bytes and a fixed score. "Live" is a role, and it can be given to any version at any time. If both are kept apart, everything gets simple:

- Going live and going back take the same small step: a pointer moves. No file is copied.
- Any report can say "version 7", and it means the same forever.
- A second role, such as "being tested", is a second pointer.

This is how Git works with commits and branches, how Docker works with digests and tags, and how a blue-green deployment works.

## Explanation

The list `_row` is the whole trick. `live` is its last element, `promote` appends, and `rollback` removes the last one.

Going back to "version number minus one" is a common mistake. Version 6 may never have been live, because it was worse in the tests. What you want on a Friday evening is the model that ran without trouble until Thursday.

A real registry also keeps where each version comes from: the commit of the code, the fingerprint of the data, the settings. Otherwise you can go back to a model, but you cannot make it again.

## Afterwards

<details>
<summary>Why should a trained model never be overwritten?</summary>

Then there is no way back, and nobody can say later which model gave a certain answer. A new model gets a new number, and a pointer says which one is live.

</details>

<details>
<summary>Where does a rollback lead: to the version with the next lower number?</summary>

No. To the version that was live before. The one with the next lower number may never have been live.

</details>
