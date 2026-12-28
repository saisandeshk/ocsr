---
name: python-lockfile-staleness
title: Is 1.10 newer than 1.9?
tags: [packages, sorting]
difficulty: Beginner
---

## Statement

As numbers, 1.10 is less than 1.9. As texts, "1.10" comes before "1.9" as well. As *versions*, 1.10 is the newer one, because each part counts for itself: 10 is more than 9. A tool that compares versions the wrong way tells you that all is up to date when it is not.

Write

- `version_key(version)`: something that Python can compare, so that a newer version always has the larger key.
- `outdated(declared, locked)`: `declared` maps a package to the lowest version that your project needs, `locked` maps a package to the version in the lock file. Return the names, sorted, of all declared packages that are missing in the lock or are locked at a version that is too low.

A version is a row of numbers with dots. It may have a mark at the end: `a`, `b` or `rc`, followed by a number. These are test versions that come *before* the real one:

```text
2.0a1  <  2.0a2  <  2.0b1  <  2.0rc1  <  2.0  <  2.0.1  <  2.1a1
```

### Example

```python
print(sorted(["1.10", "1.9", "2.0", "2.0rc1", "1.9.1"], key=version_key))
lock = {"numpy": "2.0rc1", "tqdm": "4.66.1"}
print(outdated({"numpy": "2.0", "tqdm": "4.6"}, lock))
```

```text output
['1.9', '1.9.1', '1.10', '2.0rc1', '2.0']
['numpy']
```

### Rules

- Zeros at the end mean nothing: `1.2` and `1.2.0` have equal keys. So have `2rc1` and `2.0rc1`.
- `version_key` only has to compare correctly. What it looks like is up to you.
- Packages in the lock that nobody declared are not looked at.

### Hints

<details>
<summary>Hint 1: what can Python compare part by part?</summary>

Tuples and lists of numbers: `(1, 10) > (1, 9)`. How do you get from the text to the numbers?

</details>

<details>
<summary>Hint 2: before the real one</summary>

Give each kind of mark a rank, and "no mark" the highest one. The key is then a pair: first the numbers, then the rank with its own number.

</details>

<details>
<summary>Hint 3: taking a version apart</summary>

`re.fullmatch(r"([\d.]+)(?:(a|b|rc)(\d+))?", version)` gives the three pieces. The last two are `None` if there is no mark.

</details>

## Theory

### A key instead of a comparison

You could write a function that says which of two versions is newer. A *key* is better: it turns one version into something that has an order already. Then `sorted`, `max`, `<` and every other tool work without further help. The whole knowledge about versions stands in one place.

### Why the trailing zeros have to go

For tuples, `(1, 2) < (1, 2, 0)`, because the shorter one ends first. For versions, both are the same. Without cutting off the zeros, a lock with `1.2` would never satisfy a wish for `1.2.0`.

## Explanation

The numbers are the first part of the key and the rank is the second, so the mark counts only among versions with the same numbers. `2.0rc1` lies above every `1.x` and below `2.0`.

In real projects, use `packaging.version.Version`. It knows further cases, such as `1.0.post1`, `1.0.dev3` and local builds like `2.6.0+cu126`. This problem shows what it does inside.

pip ignores test versions unless you ask for one. That is why `pip install numpy` never gives you an `rc` by accident.

## Afterwards

<details>
<summary>Why must version numbers not be compared as texts or as decimal numbers?</summary>

Each part counts for itself. As a text and as a decimal number, 1.10 is less than 1.9, but it is the newer version.

</details>

<details>
<summary>What is the advantage of a key function over a function that compares two values?</summary>

It gives each value something with an order of its own. Then sorting, maximum and comparison all work with the tools that exist.

</details>
