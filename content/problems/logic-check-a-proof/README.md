---
name: logic-check-a-proof
title: A program that believes nothing (checking a proof)
tags: [logic, proofs, pattern matching]
difficulty: Intermediate
---

## Statement

Finding a proof can take years. Checking one takes no idea at all, if every line says why it is true: look at the reason, look at the lines it refers to, and decide. That is work for a program, and such programs have found gaps in published papers. You write a small one.

A formula is any text that stands for a claim, or `("not", a)`, `("and", a, b)`, `("or", a, b)` or `("if", a, b)`. A proof is a list of lines. A line is a tuple of a formula, the name of a reason, and the positions of the earlier lines on which it relies:

| formula | reason | is right if |
| --- | --- | --- |
| `c` | `"given"` | `c` is one of the formulas that are given |
| `("and", a, b)` | `"both", i, j` | line `i` is `a` and line `j` is `b` |
| `c` | `"part", i` | line `i` is an `"and"`, and `c` is one of its parts |
| `("or", a, b)` | `"either", i` | line `i` is `a` or `b` |
| `b` | `"apply", i, j` | line `i` is `("if", a, b)`, line `j` is `a` |
| `("not", a)` | `"deny", i, j` | line `i` is `("if", a, b)`, line `j` is `("not", b)` |
| `("if", a, c)` | `"chain", i, j` | line `i` is `("if", a, b)`, line `j` is `("if", b, c)` |
| `c` | `"cases", i, j, k` | line `i` is `("or", a, b)`, line `j` is `("if", a, c)`, line `k` is `("if", b, c)` |

So a whole line is `(("and", a, b), "both", i, j)`, for example. Write two functions.

- `first_fault(given, proof)` returns the position of the first line that is not right, or `None` if all are. `given` is a list of formulas.
- `proves(given, proof, claim)` returns whether the proof has no fault and its last line is `claim`.

### Example

A proof by cases that $n^2 + n$ is even for every whole number $n$. Then a famous mistake: from "if it rains, the street is wet" and "the street is wet", somebody concludes that it rains.

```python
given = [
    ("or", "n is even", "n is odd"),
    ("if", "n is even", "n(n+1) is even"),
    ("if", "n is odd", "n+1 is even"),
    ("if", "n+1 is even", "n(n+1) is even"),
]
proof = [(f, "given") for f in given]
proof.append((("if", "n is odd", "n(n+1) is even"), "chain", 2, 3))
proof.append(("n(n+1) is even", "cases", 0, 1, 4))
print(first_fault(given, proof), proves(given, proof, "n(n+1) is even"))
rain = [("if", "rain", "wet"), "wet"]
guess = [(rain[0], "given"), ("wet", "given"), ("rain", "apply", 0, 1)]
print(first_fault(rain, guess))
```

```text output
None True
2
```

### Rules

- Positions count from 0. A line may refer to earlier lines only, not to itself and not to a later one. A negative number is no position.
- A line with a reason that is not in the table, or with too many or too few positions, is not right.
- Two formulas are the same only if they are written in the same way. `("or", "p", "q")` is another formula than `("or", "q", "p")`.
- A proof without lines has no fault, and proves nothing.
- A line that is wrong as a claim is of no interest: only whether it follows from the lines it names.

### Hints

<details>
<summary>Hint 1: first look, then compare</summary>

Before you use a position, check that it is one: whole, not negative, and smaller than the position of this line. `lines[-1]` is no error in Python, and it would let a proof use its own last line.

</details>

<details>
<summary>Hint 2: shapes</summary>

Python's `match` compares shapes and gives names to the parts at the same time. `case "apply", [("if", a, b), c], _:` fits a reason, a list of two lines, the first of which is an "if", and any claim. What is left to check then?

</details>

<details>
<summary>Hint 3: everything else is wrong</summary>

Write one branch for each row of the table and `return False` below. A checker that lists what is allowed is safer than one that lists what is forbidden.

</details>

## Theory

### Why one can rely on it

Each row of the table is safe: if the lines that it names are true, its formula is true as well. For "apply" and "cases" you can see this from a truth table with 4 and with 8 rows. Now go through a proof without fault from the top. The first line can only be given. Each later line relies on lines above it. So if everything given is true, all lines are true, one after the other. This is a proof by induction over the number of lines.

It is also why a line may not refer to a later one. With `(p, "part", 1)` and `(("and", p, p), "both", 0, 0)`, each line would hold up the other, and nothing would hold up both.

### What it does not tell

If `first_fault` finds something, the *proof* is wrong. The claim may be true all the same. And if there is no fault, the claim follows from what is given. Whether that is true is another question, and no checker can answer it.

## Explanation

`match` keeps the program close to the table: one row, one case. The names in a pattern cannot be repeated, so whether two parts are equal is asked behind it.

The mistake in the example has a name, *affirming the consequent*. It looks like "apply", and the roles of the two parts are exchanged. Another one is to conclude "not b" from "if a, then b" and "not a". The checker rejects both, because no row of the table fits. It does not know these mistakes, and does not have to.

The programs that mathematicians use work on the same principle. Lean, Coq and Isabelle have a small core with a few dozen rules, and everything has to pass through it. The rest of the program is large, helps to find proofs, and may have bugs: a wrong proof is still rejected at the core. In this way the four color theorem was checked in 2005, and the best way to stack spheres in 2014.

To find out *whether* a claim follows at all, one needs a search. For formulas like these, [a solver for logical formulas](verify-dpll) does it.

## Afterwards

<details>
<summary>Why is a proof checker so much smaller than a program that finds proofs?</summary>

It only compares each line with the few rules that are allowed. It needs no idea which line could come next.

</details>

<details>
<summary>Given "if A, then B". What may you conclude from B, and what from "not B"?</summary>

From B nothing: B may have another reason. From "not B" follows "not A".

</details>

<details>
<summary>What is a proof by cases?</summary>

One shows that at least one of several cases always holds, and that the claim follows in each of them. Then it holds in general, and one need not know which case it is.

</details>
