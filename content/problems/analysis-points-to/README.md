---
name: analysis-points-to
title: Who else can change this variable? (pointer analysis)
tags: [program analysis, pointers, compilers]
difficulty: Intermediate
---

## Statement

A compiler would like to keep `x` in a register during a loop. In the loop stands `*p = 5`. If `p` can hold the address of `x`, that line changes `x`, and the register holds an old value. So the compiler has to know for each pointer where it may point.

A program is a list of statements, each a tuple of its kind and two names:

| statement | in C | it says |
| --- | --- | --- |
| `("address", p, q)` | `p = &q` | `p` may point to `q` |
| `("copy", p, q)` | `p = q` | `p` may point to all that `q` may point to |
| `("load", p, q)` | `p = *q` | the same, for each variable that `q` may point to in place of `q` |
| `("store", p, q)` | `*p = q` | the same, for each variable that `p` may point to in place of `p` |

The analysis looks at the statements as a set, whatever their order: each may run at any time and any number of times. With $S(v)$ for the set of all variables that `v` may point to, the four lines are

$$\begin{aligned}
\text{address:} \quad & q \in S(p) \\
\text{copy:} \quad & S(q) \subseteq S(p) \\
\text{load:} \quad & S(x) \subseteq S(p) \text{ for all } x \in S(q) \\
\text{store:} \quad & S(q) \subseteq S(x) \text{ for all } x \in S(p)
\end{aligned}$$

Write two functions.

- `points_to(program)` returns a dictionary with $S(v)$, a set of names, for each variable `v` that occurs in the program. The sets are the smallest ones that fulfill all lines.
- `may_change(program, x)` returns the numbers of the statements that may give `x` a new value, in rising order: those that assign to `x` by its name, and each store through a pointer that may point to `x`.

### Example

```python
program = [
    ("address", "p", "x"),  # 0  p = &x
    ("address", "q", "y"),  # 1  q = &y
    ("address", "r", "z"),  # 2  r = &z
    ("copy", "p", "q"),     # 3  p = q
    ("store", "p", "r"),    # 4  *p = r
    ("load", "t", "q"),     # 5  t = *q
]
for name, targets in sorted(points_to(program).items()):
    print(name, sorted(targets))
print(may_change(program, "x"), may_change(program, "z"))
```

```text output
p ['x', 'y']
q ['y']
r ['z']
t ['z']
x ['z']
y ['z']
z []
[4] []
```

If the lines run once, from the top to the bottom, statement 4 changes only `y`. The analysis does not look at the order, so it has to say that `x` may change too.

### Rules

- Every name that occurs in the program is a key of the dictionary, also one that points nowhere. Its set is empty then.
- `p` and `q` may be the same name, and a variable may point to itself.
- `may_change` returns an empty list for a name that the program does not have.
- An `"address"` statement counts as a change of `p`, and not of `q`.

### Hints

<details>
<summary>Hint 1: one statement is not enough</summary>

`*p = r` adds something to all variables in $S(p)$. If $S(p)$ grows later, the statement has more to do. What do you have to repeat, and until when?

</details>

<details>
<summary>Hint 2: two questions for each statement</summary>

Which variables get something, and what do they get? A store answers the first question with a whole set. A load answers the second one with a union.

</details>

<details>
<summary>Hint 3: a set that changes while you walk over it</summary>

With `*p = p`, or when `p` points to itself, the set that you go through is also one that you add to. Python stops with an error then. Work out first what is new, as a set of its own.

</details>

## Theory

### Why this ends, and what it costs

A set only ever gets more names. With $n$ variables there are at most $n^2$ pairs of a pointer and a target, so there are at most $n^2$ changes. In the form that is used in practice the cost grows with $n^3$ in the worst case. Most programs are far from it.

### Which mistakes it makes, and which not

Whatever happens in a real run is in the sets. This is what makes the answer *no* worth something: if `x` is not in $S(p)$, no run ever changes `x` through `p`, and it may stay in its register.

The answer *yes* may be wrong. The analysis forgets the order of the statements, it does not know which branch is taken, and it takes each variable for the same one in all calls of a function. Each of these can be made exact to some degree, and each costs time.

No analysis can always be exact here. A program could set `p = &x` after a computation of which nobody can say whether it ends.

## Explanation

The loop looks like that of [live variables](analysis-live-variables), and works for the same reason: start with nothing, apply all rules, stop when a round adds nothing. The difference is that the rules themselves depend on the result. Which variables a store writes to is known only when the pointers are known, and the pointers depend on the stores.

This is the analysis of Lars Ole Andersen, from 1994. Real versions do not go through all statements again. They keep a graph with an edge from `q` to `p` for each inclusion and a list of the variables that have news, and they join all variables on a circle of copies, because these must have the same set.

There is a faster and coarser one by Bjarne Steensgaard, from 1996. For `p = q` it makes the two sets *equal*, so it needs only a structure for joining sets, and its time is almost linear. In the example, `q` would then point to `x` as well.

## Afterwards

<details>
<summary>A pointer analysis says that p may not point to x. What can you rely on, and what if it says that it may?</summary>

"Not" holds for every run, so a compiler can use it. "May" can be a false alarm: perhaps no run ever does it.

</details>

<details>
<summary>Why does one pass over the statements not suffice, even though their order does not matter?</summary>

A load or a store works on sets that other statements still fill. When one of these grows, the statement has more to pass on.

</details>

<details>
<summary>What does p = q do in Andersen's analysis, and what in Steensgaard's?</summary>

In Andersen's, p gets all that q may point to, and q stays as it is. In Steensgaard's, both get the same set. That is faster and less exact.

</details>
