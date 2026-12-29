---
name: verify-clause-learning
title: Learn from every dead end, and prove that there is no way (CDCL)
tags: [verification, sat solver, proofs]
difficulty: Mastery
---

## Statement

A [solver that guesses and goes back](verify-dpll) repeats its mistakes. If the guesses 1, 2 and 3 contradict each other, it finds that out again for every choice of all the guesses that it made in between. Modern solvers analyze each contradiction, find out which guesses were really to blame, and write that down as a new clause. With this one idea, formulas with millions of variables became solvable, and with them the verification of processors and the planning of software versions.

It has a second gift. "Here is a solution" can be checked. "There is none" is a claim, and a solver is a program with bugs. But the learned clauses are a proof that a much simpler program can check.

Clauses are tuples of literals: `v` for "variable `v` is true" and `-v` for "it is false". *Drawing conclusions* means: a clause whose literals are all false except for one makes this one true, again and again. The function `propagate(clauses, known)` does it. It returns `None` if it meets a contradiction.

Write three functions.

- `implied(clauses, clause)` returns whether `clause` follows by drawing conclusions alone: assume that all of its literals are false, and see whether this leads to a contradiction.
- `is_proof(clauses, proof)` returns whether the list `proof` shows that `clauses` have no solution: each clause in it is `implied` by `clauses` together with the ones before it in the proof, and the last one is the empty clause `()`, which can never be true.
- `solve(clauses)` returns `("sat", values)` with a dictionary from variables to `True` or `False`, or `("unsat", proof)`.

### Example

Five pigeons do not fit into four holes if each hole has room for one. The solver needs some learned clauses for that, and the checker accepts them. The bare claim that there is no solution is not accepted.

```python
from itertools import combinations

def pigeons(n, holes):
    inside = [[p * holes + h + 1 for h in range(holes)] for p in range(n)]
    clauses = [tuple(row) for row in inside]
    for h in range(holes):
        for a, b in combinations(inside, 2):
            clauses.append((-a[h], -b[h]))
    return clauses

clauses = pigeons(5, 4)
answer, proof = solve(clauses)
print(answer, len(clauses), len(proof) > 1)
print(is_proof(clauses, proof), is_proof(clauses, [()]))
print(solve(pigeons(4, 4))[0])
```

```text output
unsat 45 True
True False
sat
```

### Rules

- No clause contains a variable twice, neither those in `clauses` nor yours in the proof.
- `values` makes every clause true. Variables that do not matter can be missing. For an empty list of clauses, `("sat", {})` is right.
- `clauses` can contain clauses with one literal, and the empty clause. If conclusions alone lead to a contradiction, the proof can be `[()]`.
- An empty list is no proof.
- The tests have formulas with 60 variables and 250 clauses, and others in which most of the variables have nothing to do with the contradiction. A search that does not learn takes hours for these. The order of your guesses is free.
- Nothing that is passed in is changed.

### Hints

<details>
<summary>Hint 1: what to remember about each literal</summary>

Keep a list, the *trail*, of all literals that are true, in the order in which they became true. For each one, remember its *level*, the number of guesses that had been made, and its *reason*: the clause that made it true, or `None` for a guess. At a contradiction, some clause has all of its literals false.

</details>

<details>
<summary>Hint 2: what was to blame?</summary>

Begin with the clause that is false. Take the one of its literals that became false last, and replace it by its reason: all other literals of the clause that forced it. What you get is false too, and it follows from the clauses. Go on until only one literal of the current level is left. That is the clause to learn.

</details>

<details>
<summary>Hint 3: where to go back to</summary>

Look at the learned clause. One literal belongs to the current level, all others to earlier ones. Go back to the highest level among the others, or to 0 if there are none. All others are still false there, so the clause forces its last literal at once. No guess has to be turned around by hand.

</details>

## Theory

### Why a learned clause is true

Let $C = (x \lor c_1 \lor \dots)$ be a clause that is false now, and let $D = (\bar{x} \lor d_1 \lor \dots)$ be the reason why $\bar x$ is true. Whatever the values are, one of $x$ and $\bar x$ is false. So at least one literal of $c_1, \dots, d_1, \dots$ has to be true. The clause of all these literals therefore follows from $C$ and $D$. This is called *resolution*. Each step of the analysis is one, so the learned clause follows from the formula, and holds for all guesses.

### Why the checker accepts it

Assume that all literals of the learned clause are false. Its literals of earlier levels are false, and its last one, the *first unique implication point*, is one through which all conclusions of the current level went that led to the contradiction. So the same conclusions can be drawn again, one after the other, and end at the same contradiction. The checker needs no guess and no knowledge of how the solver works.

## Explanation

The jump back over many levels is as important as the clause. If the last twenty guesses had nothing to do with the contradiction, they are skipped at once. The old solver would have tried the other value for each of them.

Which variable to guess next is the other half of the skill. A simple rule works astonishingly well: prefer variables that occurred in the latest analyses. The solver then stays with one difficult part of the formula until it is done.

Fast solvers look at two literals of each clause only. As long as both are not false, the clause cannot force anything. That saves most of the memory accesses, and it needs no work when going back. They also forget most of what they learn, and start over regularly while keeping their clauses.

For pigeons and holes, every proof of this kind is exponentially long in the number of holes. That is a theorem of Haken from 1985. With 15 holes, no solver of this kind gets through, although every child sees the answer. A person counts, and counting cannot be said briefly in clauses.

Proofs can be large. The one for a question about colored numbers and the theorem of Pythagoras had 200 terabytes in 2016. In the yearly competition of the solvers, "there is no solution" counts only with a proof.

## Afterwards

<details>
<summary>What does a modern SAT solver learn from a contradiction?</summary>

A new clause that follows from the formula and forbids the combination of guesses that led to it. It is found by replacing literals by the reasons that forced them.

</details>

<details>
<summary>How can one check the claim that a formula has no solution?</summary>

With the learned clauses in their order. Each of them follows from the ones before by drawing conclusions alone, and the last one is the empty clause.

</details>

<details>
<summary>Why can the solver jump back over several guesses at once?</summary>

The learned clause names the guesses that were to blame. Those that do not occur in it have nothing to do with the contradiction.

</details>
