---
name: python-lock-sync-plan
title: A plan that is empty the second time
tags: [packages, state]
difficulty: Beginner
---

## Statement

`uv sync` makes an environment equal to its lock file. It does not delete everything and start over. It compares what *is* with what *should be*, and does only what is missing. Run it a second time, and it does nothing. Terraform, Kubernetes and many backup tools work by the same pattern.

Write both halves of it:

- `plan(should, now)`: both arguments map a package to a version. Return the list of steps that lead from `now` to `should`. A step is a tuple `(package, old, new)`, where `None` stands for "not installed". So `("numpy", None, "2.1")` installs, `("numpy", "1.9", "2.1")` replaces, and `("numpy", "1.9", None)` removes. The steps are sorted by package.
- `apply(steps, now)`: the new state after these steps, as a new dictionary. If the state is not what a step expects, that is, if `old` is not what is installed, raise a `ValueError` and change nothing.

### Example

```python
now = {"numpy": "1.26", "tqdm": "4.66", "nose": "1.3"}
should = {"numpy": "2.1", "tqdm": "4.66", "ruff": "0.6"}
steps = plan(should, now)
print(*steps, sep="\n")
print(plan(should, apply(steps, now)))
```

```text output
('nose', '1.3', None)
('numpy', '1.26', '2.1')
('ruff', None, '0.6')
[]
```

### Rules

- A package that is already right appears in no step.
- `apply` never changes `now`, neither when it works nor when it fails.
- Every package appears in at most one step.

### Hints

<details>
<summary>Hint 1: every package that anybody knows</summary>

Go over the names of both dictionaries together. For each one, ask both sides with `get`, which says `None` for a missing one.

</details>

<details>
<summary>Hint 2: removing</summary>

A step with `new = None` must not leave the package in the state with the version `None`. It has to be gone.

</details>

## Theory

### Say what should be, not what to do

A script with commands ("install this, remove that") is right only for the state that its author had in mind. Run it twice, or on another machine, and it does something else. A description of the goal works from every state. The program finds out the steps by itself. This is called *declarative*.

That the second run does nothing is called *idempotence*, and it has a practical use: if a run breaks off in the middle, you run it again.

### Why look at the plan first?

A plan is data. One can print it, count it, have somebody approve it, and stop if it wants to remove 400 packages. Between the plan and its execution, somebody else may have changed the state. That is what the check in `apply` is for: it refuses to work from a picture that is out of date.

## Explanation

`plan` treats all three cases with a single rule: if the two answers differ, there is a step. Installing, replacing and removing are only names for which side says `None`.

`apply` works on a copy. If a step in the middle does not fit, the half-changed copy is thrown away, and the caller's state is as it was.

`uv sync` removes what is not in the lock, and `uv sync --inexact` leaves it. Without the removal, an environment collects packages over the years, and a program may work only because of one that nobody has written down.

## Afterwards

<details>
<summary>What does it mean that a command is idempotent?</summary>

Running it a second time changes nothing. So it can be run again without fear after it broke off.

</details>

<details>
<summary>Why separate the plan from its execution?</summary>

A plan can be looked at, approved or refused before anything happens. And the execution can check that the state is still the one for which the plan was made.

</details>
