---
name: compiler-ssa
title: Every variable is written once (SSA and dominance frontiers)
tags: [compilers, graphs, dominance]
difficulty: Mastery
---

## Statement

`x = 1; x = x + 1; y = x`. Which `x` does the last line read? A compiler asks that for each use of each variable, all the time. So nearly every compiler rewrites the program first, such that each variable has exactly one place where it gets its value. This is called *static single assignment*, SSA. In a straight program one numbers the variables. The difficulty is a place where two ways meet, and each of them has written `x`. There a new kind of step is needed, $x_3 = \phi(x_1, x_2)$: take the first one if we came the first way, and the second one if we came the other way.

A program is a dictionary from names to blocks, and it starts with the first block. A `Block(steps, end)` has a list of steps `(target, op, *args)` and one end: `("jump", block)`, `("if", variable, block, block)` or `("return", variable)`. The operations are `"set"`, `"+"`, `"-"`, `"*"` and `"<"`, and arguments are names of variables or integers.

A block $d$ *dominates* a block $b$ if every way from the start to $b$ passes through $d$. Each block dominates itself.

Write three functions.

- `dominators(program)` returns for each block the set of the blocks that dominate it.
- `frontiers(program)` returns for each block $d$ its *dominance frontier*, the set of the blocks at which its power ends: $d$ dominates a direct predecessor of $b$, but $d$ does not dominate $b$ itself, or it is $b$.
- `to_ssa(program, params=())` returns the program in SSA form. `params` are the variables that have a value before the program starts.

### Example

A loop that adds up the numbers below `n`. At its head two ways meet: from the start, and from the end of the loop.

```python
program = {
    "start": Block([("s", "set", 0), ("i", "set", 0)], ("jump", "head")),
    "head": Block([("c", "<", "i", "n")], ("if", "c", "body", "end")),
    "body": Block([("s", "+", "s", "i"), ("i", "+", "i", 1)], ("jump", "head")),
    "end": Block([], ("return", "s")),
}
print({name: sorted(found) for name, found in frontiers(program).items()})
ssa = to_ssa(program, params=["n"])
for name, block in ssa.items():
    print(name, *block.steps, block.end, sep="\n    ")
print(run(program, {"n": 10}), run(ssa, {"n": 10}))
```

```text output
{'start': [], 'head': ['head'], 'body': ['head'], 'end': []}
start
    ('s.1', 'set', 0)
    ('i.1', 'set', 0)
    ('jump', 'head')
head
    ('c.1', 'phi', {'start': None, 'body': 'c.2'})
    ('i.2', 'phi', {'start': 'i.1', 'body': 'i.3'})
    ('s.2', 'phi', {'start': 's.1', 'body': 's.3'})
    ('c.2', '<', 'i.2', 'n')
    ('if', 'c.2', 'body', 'end')
body
    ('s.3', '+', 's.2', 'i.2')
    ('i.3', '+', 'i.2', 1)
    ('jump', 'head')
end
    ('return', 's.2')
45 45
```

### Rules

- In the result each name is the target of one step at most. The new names are the old one, a dot and anything after it. A parameter keeps its name for the value that it has at the beginning, and gets new names for later ones. The blocks and their order stay, and so do the steps apart from the names.
- $\phi$ steps are `(target, "phi", sources)`, where `sources` is a dictionary from each direct predecessor of the block to the name that the variable has at its end, or `None` if it has no value there. They stand before all other steps of the block, sorted by the old name of the variable. All $\phi$ steps of a block read at the same moment. The given function `run` knows them.
- A variable gets a $\phi$ step exactly in the blocks that you find like this: begin with all blocks that write the variable, and add the blocks in their frontiers. A $\phi$ is a write too, so go on with the frontiers of the new blocks until nothing is added.
- Every block can be reached from the first one, and no block jumps to the first one. If both ways of an `if` lead to the same block, this block has one predecessor there.
- A variable is not read before it has a value, on any way through the program. The program that is passed in is not changed.

### Hints

<details>
<summary>Hint 1: dominators as a circle of questions</summary>

A block is dominated by itself and by what dominates *all* of its predecessors. In a loop, that depends on itself. Start with "everything dominates everything", except for the first block, and take away until nothing changes.

</details>

<details>
<summary>Hint 2: which name is the newest one?</summary>

Each block except the first has one closest dominator, the one that has the most dominators itself. This makes a tree. Walk down this tree and carry a dictionary from the old names to the newest ones. Why does a block see exactly the names of its parent in the tree at the parent's end?

</details>

<details>
<summary>Hint 3: who fills in the sources of a φ?</summary>

Not the block in which it stands, but its predecessors. When you have finished with a block, go to each block that can follow it, and tell its $\phi$ steps your newest names.

</details>

## Theory

### Why the frontier is the right place

Let the block $d$ write `x`. In every block that $d$ dominates, all ways come through $d$, so this value is the only one that can arrive, unless somebody else writes `x` on the way. No $\phi$ is needed there. The frontier consists of the first blocks that one can reach from $d$ and also around $d$. There a second value can arrive: another one, or the one from before. So exactly there the ways of two values meet for the first time.

The $\phi$ at this place writes a new name, and this one has a frontier too. That is why it has to be repeated.

In a loop, the head is in its own frontier. It dominates the last block of the loop, which jumps back to it, and it does not *strictly* dominate itself. That is why the definition says "or it is $b$".

### Why the walk down the tree is enough

If a block writes nothing and has no $\phi$ for `x`, then the value of `x` at its beginning is the one that `x` has at the end of its closest dominator. If a different value could arrive on some way, the two ways would meet somewhere below the dominator, and there would be a $\phi$ in between.

## Explanation

After the rewriting, each question has a short answer. "Which value does this line read?" The name says it. If two lines compute `a.1 + b.2`, they compute the same, because neither name can have changed in between. A step whose name is never read can go. In the old form, each of these needed an analysis of the whole program.

The shortest way to a correct result would be a $\phi$ for each variable in each block with two predecessors. It works, and a large program gets hundreds of thousands of $\phi$ steps that choose between equal names. The frontier is what makes the form small.

All $\phi$ steps of a block read at the same time. If a loop swaps two variables, its head has `a.2 = phi(…, b.2)` and `b.2 = phi(…, a.2)`. Whoever turns these into two ordinary copies, one after the other, loses one of the values. This was a real bug in compilers and is known as the swap problem.

The solution computes the dominators in a simple way, whose time grows with the square of the number of blocks. Real compilers use faster methods, which walk up the tree of the dominators. They also leave out a $\phi$ whose variable is not read afterwards.

A processor has no $\phi$. At the end the compiler replaces each one by copies at the ends of the predecessors, and [the assignment to registers](compiler-register-coloring) makes most of these copies disappear.

## Afterwards

<details>
<summary>What does it mean that a block dominates another one?</summary>

Every way from the start of the program to the second block passes through the first one.

</details>

<details>
<summary>Where does SSA form need a φ for a variable?</summary>

In the dominance frontier of each block that writes it: where a way from this block meets a way that does not come through it. Since a φ is a write too, the frontiers of those blocks count as well.

</details>

<details>
<summary>What does a compiler gain from SSA form?</summary>

Each name has one value and one place where it is made. So the source of each use is known at once, and equal expressions, constants and unused steps can be found without following all paths.

</details>
