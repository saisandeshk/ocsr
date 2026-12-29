---
name: arch-coupling
title: Who may depend on whom? (coupling, measured in the source code)
tags: [architecture, software-engineering, parsing]
difficulty: Intermediate
---

## Statement

In a large program, some parts are used by all others. A change there shakes everything, so they should change rarely. Other parts use many and are used by nobody. They can be changed at any time. Trouble begins where a part that everybody relies on depends itself on one that changes every week. Nobody has decided this. Somebody needed a function one evening and wrote an `import`.

Such things can be found automatically, because all dependencies are in the source code. For this you need three functions. A *module* is a file, and its name has dots, such as `app.prices.table`. The *part* to which it belongs is the name without its last piece, `app.prices`. The function `part_of(module)` is given.

- `uses(sources)` gets a dictionary from the name of a module to its source code. It returns a dictionary from each module to the set of the *other modules in `sources`* that it imports.
- `measure(used)` gets this dictionary and returns one from each part to a triple `(incoming, outgoing, instability)`. `incoming` is the number of modules outside of the part that use something in it. `outgoing` is the number of modules outside of the part that are used by it. The instability is

$$
I = \frac{\text{outgoing}}{\text{incoming} + \text{outgoing}}
$$

- `uphill(used)` returns the sorted list of all pairs `(a, b)` of different parts such that a module of `a` uses one of `b`, though `b` has the *larger* instability.

An instability of 0 means that others depend on this part, and it on nobody. It is hard to change. With 1, it is the opposite.

### Example

```python
sources = {
    "app.base.clock": "import time",
    "app.prices.table": "from . import season",
    "app.prices.season": "import app.base.clock\nimport app.report.month",
    "app.rental.start": "from app.prices import table\nfrom ..base import clock",
    "app.rental.finish": "from ..prices.table import total\nimport app.base.clock",
    "app.report.month": "from ..rental import finish",
    "app.report.year": "from app.rental import start\nfrom ..prices import table",
}
used = uses(sources)
print(sorted(used["app.prices.season"]))
for part, numbers in measure(used).items():
    print(f"{part:11}", *numbers)
print(uphill(used))
```

```text output
['app.base.clock', 'app.report.month']
app.base    3 0 0.0
app.prices  3 2 0.4
app.rental  2 2 0.5
app.report  1 3 0.75
[('app.prices', 'app.report')]
```

The prices, on which nearly everything depends, use the monthly report. This one line of `season` makes the prices depend on the rental as well, and through it on themselves.

### Rules

- Each name has at least one dot. A name in `sources` is always a file, and never a folder.
- `import a.b.c` uses the module `a.b.c`, also with `as`. `from a.b import c` uses the module `a.b.c` if there is one, and otherwise the module `a.b`.
- A dot at the beginning stands for the folder in which the file lies, two dots for the one above, and so on. In the module `app.prices.season`, `from . import x` means `app.prices.x`, and `from ..base import clock` means `app.base.clock`.
- Imports within functions count too. Everything that is not in `sources` is ignored, and so is a module that imports itself.
- `measure` returns the parts in alphabetical order. If a part has no dependencies in either direction, its instability is 0.0.

### Hints

<details>
<summary>Hint 1: do not search in the text</summary>

`ast.parse(source)` makes a tree out of the source, and `ast.walk` visits all of its nodes. Look at `ast.Import` and `ast.ImportFrom`. The second one has the fields `module`, `names` and `level`. `level` is the number of dots at the beginning.

</details>

<details>
<summary>Hint 2: module or function?</summary>

From `from a.b import c` alone, one cannot see if `c` is a file or a function in `a.b`. But you know the names of all modules. So collect both possibilities, and keep what exists.

</details>

## Explanation

The rule behind `uphill` is: depend in the direction of stability. If all arrows go downhill, there can be no circle, since the number would have to become smaller all the way around and arrive where it began. The converse is useful: in every circle of dependencies, at least one arrow goes uphill or all parts in it have the same number. So the list often shows at which arrow a circle should be cut.

How does one turn an arrow around? In the example, the prices need a number from the report. Instead of fetching it, they can say what they need, and somebody else hands it in: `season(rate)` in place of `import month`. If it is a whole service, one defines in the *stable* part what it looks like, and [the other part supplies it](pattern-injector).

A small number is not a grade. `base` has the instability 0, and this is right for something that rarely changes. It gets unpleasant if such a part is full of rules that change every month. Then every change concerns everybody. For this reason one looks at a second number as well, the share of pure interfaces in a part: what many depend on should say *what* is to be done and not *how*.

The best use of these numbers is a test. It runs with each change and fails if a new arrow goes uphill. A document with the title "architecture" is forgotten after three weeks. A test is not.

What the source code does not show are the dependencies that are nowhere written down. Two parts read the same table, or call each other over the network, or have to be changed together [as the history shows](team-change-coupling).

## Afterwards

<details>
<summary>What does an instability of 0 say about a part of a program, and what an instability of 1?</summary>

With 0, others depend on it and it on nobody, so a change is expensive. With 1, it depends on others and nobody on it, so it can be changed freely.

</details>

<details>
<summary>What does the rule of stable dependencies demand?</summary>

A part should only depend on parts that are at least as hard to change as itself.

</details>

<details>
<summary>How do you remove a dependency on a part that changes often without losing the function?</summary>

The stable part describes what it needs, as a parameter or an interface. The other part supplies it, and so the arrow points in the other direction.

</details>
