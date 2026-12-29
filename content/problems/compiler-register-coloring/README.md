---
name: compiler-register-coloring
title: Eight variables and three registers (graph coloring)
tags: [compilers, graphs, registers]
difficulty: Mastery
---

## Statement

In a program you use as many variables as you like. The processor has 16 registers, and everything else has to go to the memory, which is slower. So a compiler looks for variables that are never needed at the same time and gives them the same register. If you draw a line between any two variables that *are* needed at the same time, this means: color the points, such that no line has the same color at both ends. If that does not work with the registers that there are, some variables have to live in memory.

A program is a list of instructions `(target, op, args, following)`: the variable that gets the result, or `None`, the operation, a tuple of arguments, which are names or integers, and a tuple with the numbers of the instructions that can come next. The given function `run` shows all operations, and `live_after(program)` returns for each instruction the set of the variables that are still needed after it.

Write three functions.

- `interference(program)` returns the graph: a dictionary from each variable to the set of its neighbors. An instruction with a target makes this target a neighbor of every *other* variable that is live after the instruction. There is one exception: for `("a", "copy", ("b",), …)` the two variables `a` and `b` do not become neighbors here, since they have the same value.
- `color(graph, k, keep=frozenset())` returns `(colors, spilled)`: a dictionary from variables to numbers from 0 to `k - 1`, different for neighbors, and the set of the variables that got none.
- `allocate(program, k)` returns a program that does the same and uses only the names `"r0"` to `"r(k-1)"`. Variables that got no register live in memory: `(r, "load", (slot,), …)` reads and `(None, "store", (slot, r), …)` writes, where a slot is an integer that you choose.

### Example

A loop with eight variables. With fewer registers it does the same and goes to the memory more often.

```python
program = [
    ("n", "param", (0,), (1,)),
    ("a", "param", (1,), (2,)),
    ("b", "param", (2,), (3,)),
    ("s", "copy", (0,), (4,)),
    ("i", "copy", (0,), (5,)),
    (None, "if<", ("i", "n"), (6, 12)),
    ("t", "*", ("i", "a"), (7,)),
    ("t", "+", ("t", "b"), (8,)),
    ("u", "*", ("t", "t"), (9,)),
    ("s", "+", ("s", "u"), (10,)),
    ("j", "+", ("i", 1), (11,)),
    ("i", "copy", ("j",), (5,)),
    (None, "return", ("s",), ()),
]
print(run(program, [100, 3, 4]))
print({v: len(near) for v, near in interference(program).items()})
for k in (6, 5, 4, 3, 2):
    print(k, run(allocate(program, k), [100, 3, 4]))
```

```text output
(3075550, 0)
{'n': 7, 'a': 7, 'b': 7, 's': 7, 'i': 6, 't': 5, 'u': 5, 'j': 4}
6 (3075550, 0)
5 (3075550, 102)
4 (3075550, 203)
3 (3075550, 506)
2 (3075550, 908)
```

`run` returns the result of the program and how often it has used the memory.

### Rules

- The graph has every variable that occurs as a target, in the order in which they first occur, also those without neighbors. If `b` is a neighbor of `a`, then `a` is one of `b`. Nobody is a neighbor of himself.
- `color` works like this. Take variables out of the graph one by one: always one with fewer than `k` neighbors left, if there is one. If not, take one that is not in `keep`, if there is one. Then put them back in the opposite order, and give each one a color that none of its neighbors has that are back already. If there is none, it is spilled.
- So `spilled` is empty if there was always a variable with fewer than `k` neighbors left. It can also be empty if there was not: the neighbors may have the same color by chance. Which variables are spilled is up to you otherwise. `graph` is not changed.
- `allocate` gets `k >= 2`. A program begins with instruction 0, every variable has a value before it is read, and `load` and `store` do not occur in it. The number of memory accesses is not prescribed, but it has to be 0 if the first `color` finds a register for all.
- `allocate` returns a new list, and the old one is not changed.

### Hints

<details>
<summary>Hint 1: why take out those with few neighbors first?</summary>

A variable with fewer than `k` neighbors always finds a color, whatever its neighbors have. So it is no problem, and without it the graph is smaller. In which order do you have to put them back, so that this promise holds?

</details>

<details>
<summary>Hint 2: a variable that lives in memory</summary>

Each instruction still needs its value in a register for a moment. Read it into a new, short-lived variable right before each use, and write it back right after each assignment. The new variables need registers too. So what do you have to do with the changed program?

</details>

<details>
<summary>Hint 3: numbers that move</summary>

If you put new instructions between the old ones, the numbers in `following` are wrong. Make a small list of instructions for each old one first. Then you know at which place each of these lists begins.

</details>

## Theory

### Why one may take out a point with few neighbors

If the graph without the point $v$ can be colored with $k$ colors, and $v$ has at most $k - 1$ neighbors, then its neighbors use at most $k - 1$ colors, and one is left for $v$. So the question for the whole graph and the question for the rest have the same answer. In general, no fast way is known to find out whether a graph has a coloring with $k$ colors. But the graphs of programs are friendly, and this simple rule solves most of them.

If every point has $k$ neighbors or more, nothing is lost yet. In a circle of four points each one has two neighbors, and still two colors are enough. So one takes out a point in the hope that some of its neighbors will share a color, and finds out when it is put back.

### Why it comes to an end

A spilled variable is replaced by many short ones that live for one instruction. If they were spilled again, nothing would be gained, and it would go on forever. That is what `keep` is for. In the worst case all original variables are in memory, and then no instruction needs more than two registers at the same time.

## Explanation

The neighbors come from the targets and not from pairs that are live together. Both give the same graph for most programs. But with the exception for copies, `j` and `i` in the example can get the same register. Then the copy says `r1 = r1`, and a compiler leaves it out.

With six registers the program does not need the memory, although it has eight variables. With two registers it goes to the memory for almost everything, and the result is still right. This is what a compiler does without optimization: each variable has its place in memory, and registers are used for one instruction at a time.

Which variable to spill is a question of cost. One in the innermost loop is expensive, one that is used once at the beginning is cheap. Real compilers estimate how often each instruction runs and divide by the number of neighbors.

The method is from the early 1980s and belongs to Chaitin. The hope for luck was added by Briggs. GCC uses a descendant of it. Compilers that have to be fast, like the ones in a browser, do without the graph: they go through the program once and give registers away like seats, which takes less time and gives slightly slower code.

## Afterwards

<details>
<summary>When can two variables not share a register?</summary>

If one of them gets a value while the value of the other one is still needed later, and the two are not copies of each other.

</details>

<details>
<summary>Why can a variable with fewer than k neighbors be set aside at once?</summary>

Its neighbors use at most k − 1 colors, so one is left for it, whatever happens to the others.

</details>

<details>
<summary>What does it mean to spill a variable?</summary>

It lives in memory. Before each use it is loaded into a register, and after each assignment it is stored.

</details>
