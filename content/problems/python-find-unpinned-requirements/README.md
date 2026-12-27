---
name: python-find-unpinned-requirements
title: Versions that get along (a resolver)
tags: [packages, backtracking]
difficulty: Advanced
---

## Statement

You ask for pandas and scikit-learn. Both need NumPy, but the newest pandas wants NumPy 2 and the newest scikit-learn wants anything below 2. The newest of everything does not work together. A *resolver* looks for one version of each package so that all wishes are met, and prefers new ones. This is what happens before `pip` or `uv` download a single file.

Write `resolve(wants, releases)`:

- `wants` says what you ask for: a dictionary from a package to a range `(low, high)`. A version $v$ fits if $\text{low} \le v < \text{high}$.
- `releases[package][version]` says what this version of the package needs, in the same form as `wants`.

Versions are tuples such as `(2, 1)`, which Python compares in the right way. Return a dictionary with one version for each package that is needed, directly or by another one that you chose, and for no others. If there is no solution, raise a `ValueError`.

Search like this: take the open wishes one after the other. For the first package that has no version yet, try its fitting releases from the newest to the oldest. If a choice leads nowhere, take it back and try the next one.

### Example

```python
releases = {
    "pandas": {
        (3, 0): {"numpy": ((2, 0), (3, 0))},
        (2, 2): {"numpy": ((1, 26), (3, 0))},
    },
    "sklearn": {(1, 5): {"numpy": ((1, 19), (2, 0))}},
    "numpy": {(2, 1): {}, (1, 26): {}, (1, 24): {}},
}
anything = ((0, 0), (99, 0))
print(resolve({"pandas": anything}, releases))
print(resolve({"pandas": anything, "sklearn": anything}, releases))
```

```text output
{'pandas': (3, 0), 'numpy': (2, 1)}
{'pandas': (2, 2), 'numpy': (1, 26), 'sklearn': (1, 5)}
```

With scikit-learn in the game, both pandas and NumPy have to step back.

### Rules

- New wishes of a chosen version are handled *before* the ones that are still open, in the order in which they stand there. This and "newest first" decide which solution is found when there are several.
- A package that has a version already is not chosen again. Its version has to fit every later wish too, or this way leads nowhere.
- A package that `releases` does not know has no fitting version.
- Two packages may need each other.
- Neither of the two arguments is changed. The order of the result does not matter.

### Hints

<details>
<summary>Hint 1: what is known at each moment?</summary>

Two things: the versions that are chosen, and the list of the wishes that are still open. A function `search(open, chosen)` that returns a full solution or `None` can call itself with a bit more chosen.

</details>

<details>
<summary>Hint 2: the first open wish</summary>

It is about some package. Either this package has a version already. Then it fits, and you go on with the rest, or it does not, and this way is dead. Or it has none. Then there is a loop over its releases.

</details>

<details>
<summary>Hint 3: taking a choice back</summary>

If each call gets a *new* dictionary, as in `{**chosen, package: version}`, there is nothing to take back.

</details>

## Theory

### Why it can take long

With $k$ packages of $v$ versions each, there are $v^k$ combinations. The search cuts off most of them, because it sees a contradiction as soon as two choices do not fit. But there are cases in which nothing helps: finding versions that get along is as hard as the hardest puzzles of this kind (it is NP-complete). In practice, most packages have few conflicts, and new versions usually fit.

### Why the same wishes give different answers

Tomorrow somebody releases NumPy 2.2. The same call then gives another result, without any change on your side. So the answer is written down once, in a *lock file*, with every package, its exact version and the hash of its file. Everybody installs from this file, and nobody searches any more.

## Explanation

The solution goes through the wishes one by one and tries the newest release first. Python's `sorted(..., reverse=True)` works because tuples are compared from left to right: `(1, 26) > (1, 9)`.

The very first way that comes to mind is to take the newest version of each package and hope. It works on most days. The day on which it does not is the reason why resolvers exist.

Real resolvers learn from each dead end: "pandas 3.0 and scikit-learn 1.5 never go together" is noted, and never tried again. That turns minutes into milliseconds, and it lets them explain why there is no solution.

## Afterwards

<details>
<summary>Why can one not take the newest version of every package?</summary>

Packages need others in certain ranges. The newest version of one may exclude the newest of another, and both may need the same third one.

</details>

<details>
<summary>What does a lock file record, and why?</summary>

The exact version of every package, also of those that you never asked for, and the hash of its file. The same wishes would give another answer on another day, when there are new releases.

</details>
