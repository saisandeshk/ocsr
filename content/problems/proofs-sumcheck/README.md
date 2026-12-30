---
name: proofs-sumcheck
title: Believe a sum with a million terms after 20 questions (the sum-check protocol)
tags: [interactive proofs, polynomials, verification]
difficulty: Mastery
---

## Statement

Somebody claims: "this formula has exactly 4,178 solutions." One solution would be quick to check. But how does one check their *number*, short of going through all assignments? One asks the person who claims it, called the prover, a few random questions. A wrong claim gets caught, however cleverly it is defended. The same protocol stands inside many systems that let a weak computer check the work of a strong one.

The solutions are counted by a polynomial $g$ in $n$ variables. It is 1 for a solution and 0 for any other assignment of zeros and ones, and all computing is done modulo a large prime number $p$. The claim is about the sum

$$H = \sum_{x_1 \in \{0,1\}} \cdots \sum_{x_n \in \{0,1\}} g(x_1, \dots, x_n) \pmod p$$

There is one round for each variable. In round $i$, the numbers $r_1, \dots, r_{i-1}$ are fixed already. The prover sends a polynomial in one variable,

$$s_i(X) = \sum_{x_{i+1}} \cdots \sum_{x_n} g(r_1, \dots, r_{i-1}, X, x_{i+1}, \dots, x_n)$$

as the list of its values at $X = 0, 1, \dots, d$, where $d$ is the largest degree of $g$ in a single variable. The verifier checks that $s_i(0) + s_i(1)$ is the current claim. Then it draws a random $r_i$, and $s_i(r_i)$ is the claim for the next round. After the last round, it computes $g(r_1, \dots, r_n)$ itself, once, and compares it with the last claim.

Write both sides.

- `message(g, n, fixed, degree, p)`: what an honest prover sends when the list `fixed` holds the numbers that are fixed so far: a list of `degree + 1` numbers from 0 to $p - 1$.
- `verify(claim, g, n, degree, p, prover, rng)`: `True` if every check succeeds, otherwise `False`. `prover(fixed)` returns the prover's list for the next round. It may be an honest one or not.

`g` takes a list of $n$ numbers. `value_at(values, x, p)` is given: the value at `x` of the polynomial of degree at most `len(values) - 1` that has these values at 0, 1, 2 and so on. So is `count_polynomial(clauses, p)`, which makes `(g, degree)` from a formula.

### Example

A formula with 12 variables and 16 clauses. An honest prover, first with the right claim and then with one too many. After that a prover that bends its first message so that it fits the wrong claim.

```python
rng = random.Random(5)
clauses = [tuple(rng.choice([-1, 1]) * v for v in rng.sample(range(1, 13), 3))
           for _ in range(16)]
n, p = 12, 2**61 - 1
g, d = count_polynomial(clauses, p)
true = sum(g(x) for x in itertools.product([0, 1], repeat=n))
honest = lambda fixed: message(g, n, fixed, d, p)
def bent(fixed):
    values = honest(fixed)
    return values if fixed else [values[0] + 1, *values[1:]]
print(true, "of", 2**n, "with degree", d)
print(verify(true, g, n, d, p, honest, rng),
      verify(true + 1, g, n, d, p, honest, rng),
      verify(true + 1, g, n, d, p, bent, rng))
```

```text output
471 of 4096 with degree 6
True False False
```

The verifier has received 12 lists of 7 numbers, and has computed $g$ at one point.

### Rules

- In each round, the verifier first checks that the list has exactly `degree + 1` entries, then the sum, and then calls `rng.randrange(p)` once. It returns `False` at the first check that fails and asks nothing more.
- `verify` calls `g` exactly once, after the last round, and only if all rounds went well.
- `prover` gets a list with the numbers that are fixed so far. If it changes this list, the verifier must not notice.
- What the prover sends may be any whole numbers. They are meant modulo $p$, and so are the claim and what `g` returns.
- $n \ge 1$, and $p$ is a prime number larger than `degree`.

### Hints

<details>
<summary>Hint 1: what is summed in a message?</summary>

The variables before $X$ are fixed, $X$ is one of the numbers 0 to $d$, and those after it run through all zeros and ones. How many are they? `itertools.product([0, 1], repeat=...)` gives them.

</details>

<details>
<summary>Hint 2: the verifier keeps two things</summary>

The current claim, and the list of random numbers. At the end of each round both change. How does the claim change?

</details>

<details>
<summary>Hint 3: the last claim</summary>

After $n$ rounds, no sum is left. The claim says what $g$ is at one single point. Who computes it?

</details>

## Theory

### From a formula to a polynomial

For zeros and ones, "not $x$" is $1 - x$, and "$a$ and $b$" is $a \cdot b$. A clause such as "$x_1$ or not $x_2$" is false only if both parts are false, so it is $1 - (1 - x_1) \cdot x_2$. The product over all clauses is 1 for a solution and 0 otherwise. The step that makes everything possible is to put in *other* numbers than 0 and 1. As a formula this has no meaning, but the polynomial has a value everywhere.

### Why a false claim is caught

Suppose the claim is false. The honest message $s_i$ does not add up to it. So a prover who wants to pass the check has to send another polynomial, $\tilde s_i \ne s_i$. Two different polynomials of degree at most $d$ agree at no more than $d$ points, because their difference has at most $d$ roots. The verifier draws one of $p$ points. So with a probability of at least $1 - d/p$,

$$\tilde s_i(r_i) \ne s_i(r_i)$$

and then the claim for the next round is false again. The lie cannot be put down. It is carried from round to round, until at the end it is a statement on a single value of $g$, which the verifier computes itself.

Over all rounds, a false claim passes with probability at most $n d / p$. For 12 variables, degree 6 and $p = 2^{61} - 1$, that is less than $10^{-16}$.

### What it costs

The verifier reads $n(d+1)$ numbers and computes $g$ once. The prover has to add up all $2^n$ terms. That a *number* of solutions can be proved in a conversation was a surprise around 1990. It led to the theorem IP = PSPACE: whatever can be computed with a reasonable amount of memory can be proved in this way.

## Explanation

The verifier is a short loop, and each line of it is needed. Without the check of the sum, the first claim would never be used. Without the last look at $g$, a prover could invent all messages from the start. Without the check of the length, it could send a polynomial of a high degree with many roots in common with the honest one.

The order matters as well. $r_i$ is drawn *after* the message has arrived. A prover who knows it in advance picks a wrong polynomial that is right at exactly this point. So a random generator whose next number can be guessed makes the proof worthless.

The conversation can be turned into a text that everybody can check: take a cryptographic hash of all messages so far in place of the random number. The prover cannot choose it, since it depends on what it has said. Today's short proofs for large computations are built like this, with $g$ describing a circuit.

[Freivalds' check](proofs-freivalds) is a small relative: there too, a random point shows a difference that one would otherwise have to search for.

## Afterwards

<details>
<summary>What happens in one round of the sum-check protocol?</summary>

The prover sends a polynomial in one variable, the sum over all later ones. The verifier checks that its values at 0 and 1 add up to the claim, draws a random point, and takes the value there as the next claim.

</details>

<details>
<summary>Why does a prover with a false claim almost surely fail?</summary>

It has to send a wrong polynomial, and this agrees with the right one at no more than d points. A random point out of p misses them, so the next claim is false again, down to one value that the verifier computes itself.

</details>

<details>
<summary>Why does one put numbers into a formula that are neither true nor false?</summary>

Between two different polynomials of low degree, a random point shows the difference. If only 0 and 1 were allowed, they could agree at half of the points or more.

</details>
