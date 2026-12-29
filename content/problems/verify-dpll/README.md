---
name: verify-dpll
title: Is there any way to make it true? (a SAT solver, DPLL)
tags: [verification, logic, search]
difficulty: Advanced
---

## Statement

Does this package fit with all others? Can this alarm ever stay silent? Does this line of a proof follow from the ones before? Many such questions can be written as a list of *clauses* over variables that are true or false. A SAT solver looks for values that make all of them true, or shows that there are none. Many tools that prove things about programs have one inside.

The variables are the numbers 1, 2, 3 and so on. A *literal* is `v`, which says "variable `v` is true", or `-v`, which says that it is false. A clause is a tuple of literals, and it is true if *at least one* of them is. "If 1 then 2" is the clause `(-1, 2)`.

Write three functions.

- `propagate(clauses, known)` draws conclusions. `known` is a dictionary from variables to `True` or `False`. A clause with a literal that is known to be true is fulfilled and can go. A literal that is known to be false can go from its clause. If a single literal is left in a clause, it has to be true, so its variable becomes known. This may lead to more conclusions, so go on until there are none. Return the pair of the clauses that are left, without the literals that went, and the dictionary with all that is known now. If a clause has no literal left, there is a contradiction: return `None`.
- `solve(clauses, known=None)` returns a dictionary with values that make every clause true, or `None` if there are none. Draw all conclusions first. If clauses are left, guess the value of a variable in one of them, and solve the rest. If that fails, take the other value.
- `follows(clauses, claim)`: whether the clause `claim` is true for *all* values that make every clause true.

### Example

A lift: 1 is "the door is open", 2 is "the motor runs", 3 is "the brake is on", 4 is "the alarm rings".

```python
lift = [
    (-1, -2),  # not open and running at once
    (2, 3),    # the motor runs or the brake is on
    (-4, 1),   # if the alarm rings, the door opens
]
print(propagate(lift, {4: True}))
print(follows(lift, (-4, 3)))
print(follows(lift, (-3, 1)))
print(solve([*lift, (3,), (-1,)]))
```

```text output
([], {4: True, 1: True, 2: False, 3: True})
True
False
{3: True, 1: False, 4: False}
```

If the alarm rings, everything else can be concluded, without one guess. So "the brake is on when the alarm rings" follows from the rules. "The door is open when the brake is on" does not, as the last line shows. The motor is missing there, because it may run or not.

### Rules

- The clauses that `propagate` returns stand in their old order, and so do the literals in each of them. Each has at least two literals, and none contains a variable that is known.
- `solve` returns any solution. A variable that does not matter may be missing in it. For an empty list of clauses, the answer is an empty dictionary.
- An empty clause `()` can never be true.
- If the clauses contradict each other, every claim follows from them.
- No variable stands twice in a clause that is in `clauses`. A claim may contain both `v` and `-v`, and is always true then.
- The clauses and `known` are not changed.

### Hints

<details>
<summary>Hint 1: when is a literal true?</summary>

`known.get(abs(x)) == (x > 0)` asks whether the literal `x` is known to be true. If the variable is not known, `get` gives `None`, which is equal to neither `True` nor `False`.

</details>

<details>
<summary>Hint 2: a guess is one more thing that is known</summary>

`solve` can call itself with what is left, and with a dictionary that has one more entry. Where does it notice that a guess was wrong? And why is there nothing to undo then?

</details>

<details>
<summary>Hint 3: from "always" to "never"</summary>

A claim follows if there is no solution in which it is false. When is a clause false? Then *all* of its literals are. Each of these is a clause of its own that you can add.

</details>

## Theory

### How much the conclusions save

For $n$ variables there are $2^n$ ways to give them values. Most are never looked at, because each guess brings conclusions, and a contradiction ends all that would come after it. The clauses "each of $n$ birds has one of $n - 1$ holes, and no hole has two" have no solution:

| birds | variables | ways | calls of `propagate` |
| --- | --- | --- | --- |
| 4 | 12 | 4,096 | 11 |
| 6 | 30 | 1,073,741,824 | 519 |
| 8 | 56 | $7 \cdot 10^{16}$ | 45,443 |

Two things are to be seen here. It is a tiny part of all ways, and it still grows fast. For this family of formulas it has been proved that no method of this kind gets by with less than exponentially many steps.

### Where the hard ones are

Take 40 variables and random clauses with three literals. With few clauses, almost any guess works. With many, contradictions show at once. In between it is hard, and there the answer changes from yes to no:

| clauses for each variable | solvable | calls |
| --- | --- | --- |
| 3 | 100% | 21 |
| 4 | 80% | 66 |
| 4.3 | 55% | 85 |
| 5 | 20% | 69 |
| 8 | 0% | 27 |

(The mean of 40 formulas in each row.) For very many variables the change becomes a sharp step, near 4.27.

## Explanation

The method is from 1962 and named after Davis, Putnam, Logemann and Loveland. `propagate` gives back a new dictionary, so a wrong guess leaves no traces, and the second value starts from the same place as the first.

The solution guesses a variable from a shortest clause. With two literals left, a wrong guess gives a conclusion at once. Which variable one takes has no influence on the answer, and a large one on the time.

Solvers of today go through every clause only when one of two chosen literals in it becomes false. And from each contradiction they learn a new clause that says which guesses together were the reason, so that the same mistake is not made in another branch. With that they solve formulas with millions of clauses from chips and programs, though nobody knows a method that is fast for all formulas. Whether there is one is the question of P and NP.

To prove something with a solver, one asks for the opposite. Whether [two circuits compute the same](complexity-circuit-to-sat) is asked in this way. The formulas that a program gives by [weakest preconditions](verify-weakest-precondition) are treated in the same way: "is there a state in which this is false?" If the answer is no, it is proved. For numbers, a solver of this kind works together with one that knows arithmetic. This is called SMT.

## Afterwards

<details>
<summary>What is unit propagation?</summary>

If all literals of a clause but one are false, the last one has to be true. This makes a variable known, and may lead to the next conclusion.

</details>

<details>
<summary>How do you use a SAT solver to prove that a claim follows from some rules?</summary>

Add the opposite of the claim to the rules. If there is no solution, no case exists in which the rules hold and the claim does not.

</details>

<details>
<summary>Random formulas with three literals in each clause: when are they hard?</summary>

At the border between solvable and not solvable, with about 4.3 clauses for each variable. With fewer, a solution is found quickly, and with more, a contradiction.

</details>
