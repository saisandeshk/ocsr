---
name: python-layer-cache-cascade
title: One changed line, and pip installs everything again (Docker layers)
tags: [docker, caching]
difficulty: Intermediate
---

## Statement

You correct one word in your program and build the Docker image again. It downloads all packages from the beginning, for the hundredth time. The reason is the order of the lines in the Dockerfile. Docker builds an image in steps and keeps the result of each one, a *layer*. A step can take the old layer only if it is the same as last time, and *all steps before it* could do so too. The first step that has to run again takes all that follow with it.

```text
FROM python                 cached           FROM python                 cached
COPY . .                    changed          COPY requirements.txt .     cached
RUN pip install …           runs again       RUN pip install …           cached
                                             COPY . .                    changed
```

A Dockerfile is given as a list of steps. Each step is a dictionary with a `"name"`, the `"files"` that it copies (a list, often empty), the `"seconds"` that it takes, and `"needs"`, a list with the names of the steps that have to come before it. Write two functions.

- `rebuild(steps, changed)`: `changed` is the set of files that have changed since the last build. Return the names of all steps that run again, in their order.
- `best_order(steps, chance)`: `chance` is a dictionary from a file to the probability that it changes between two builds. Return the steps in the order for which the expected time of a build is lowest. The files change independently of each other, so step $i$ runs again with the probability

$$1 - \prod_{f} \big(1 - \text{chance}[f]\big)$$

where the product goes over all different files that step $i$ and the steps before it copy.

### Example

```python
def step(name, files, seconds, needs):
    return {"name": name, "files": files, "seconds": seconds, "needs": needs}

steps = [
    step("base", [], 20, []),
    step("copy all", ["app.py", "wants.txt"], 1, ["base"]),
    step("copy list", ["wants.txt"], 1, ["base"]),
    step("install", [], 90, ["copy list"]),
]
print(rebuild(steps, {"app.py"}))
best = best_order(steps, {"app.py": 0.9, "wants.txt": 0.05})
print([step["name"] for step in best])
print(rebuild(best, {"app.py"}), rebuild(best, {"wants.txt"}))
```

```text output
['copy all', 'copy list', 'install']
['base', 'copy list', 'install', 'copy all']
['copy all'] ['copy list', 'install', 'copy all']
```

### Rules

- If nothing has changed that a step copies, no step runs again. Files in `changed` that no step copies do not matter.
- In `best_order`, every step comes after all that it needs. There is always such an order. Of several equally good ones, any is fine.
- There are at most 7 steps, so you may try all orders. Every file of a step stands in `chance`.
- The steps themselves are returned, not copies, and nothing is changed.

### Hints

<details>
<summary>Hint 1: once broken, always broken</summary>

Find the first step that copies a changed file. What do you know about all steps behind it, whatever they copy?

</details>

<details>
<summary>Hint 2: what an order costs</summary>

Walk through the steps and keep the set of all files copied so far. Each step costs its seconds times the probability that at least one of these files has changed. A file that was copied twice still counts once.

</details>

<details>
<summary>Hint 3: all orders</summary>

`itertools.permutations` gives them. Leave out those in which a step stands before something it needs, and take the cheapest of the rest with `min`.

</details>

## Theory

### The rule that everybody learns, and where it comes from

"What changes rarely goes to the top." Compare two neighboring steps that do not need each other. The one on top is run again only for its own files, and the lower one for the files of both. So a slow step should not stand below a file that changes daily.

In the example, 90 seconds stand below `app.py` with a chance of 0.9. That is over 80 seconds on average for each build. In the better order, they stand below `wants.txt` only: $0.05 \cdot 91$, less than 5 seconds.

This is also why a Dockerfile often copies one file on its own and then everything. It looks like a repetition. The first copy is there so that the slow step depends on nothing else.

## Explanation

A step that runs a command, such as `RUN pip install`, copies nothing. Docker compares only the text of the command. So `RUN apt-get update` in a line of its own stays in the cache for months, and installs from an old list. For the same reason, the command is not run again when a new version of a package has come out. That is one more reason to [pin the versions](python-find-unpinned-requirements).

For `COPY`, Docker compares the content of the files, not their time. A file that was saved without a change breaks nothing. But `COPY . .` also takes log files, results and the folder `.git`, and one of them has always changed. They belong into the file `.dockerignore`.

Trying all orders is fine for 7 steps, 5,040 orders. For 15 it would be over a trillion. BuildKit, which builds images today, can also run steps that do not depend on each other at the same time, if they stand in different stages. And with `RUN --mount=type=cache`, `pip` keeps its downloads even if the step has to run again.

## Afterwards

<details>
<summary>In a Dockerfile, the third of six steps has changed. Which ones run again?</summary>

The third and all after it, even if nothing has changed for them. Each layer is built on the one before.

</details>

<details>
<summary>Why do people copy <code>requirements.txt</code> first, and the rest of the program only after <code>pip install</code>?</summary>

So that the slow installation depends only on this one file. A change in the program then leaves its layer in the cache.

</details>

<details>
<summary>What is wrong with an <code>apt-get update</code> in a line of its own?</summary>

The text of the line never changes, so its layer stays in the cache, and later steps install from an old list of packages.

</details>
