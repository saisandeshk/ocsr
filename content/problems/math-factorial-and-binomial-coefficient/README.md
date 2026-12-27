---
name: math-factorial-and-binomial-coefficient
title: Never write the factorials out
tags: [math, combinatorics, probability]
difficulty: Beginner
---

## Statement

In how many ways can one choose 6 numbers out of 49? The formula

$$\binom{n}{k} = \frac{n!}{k!\,(n-k)!}$$

begins with 49!, a number with 63 digits, and nearly all of it cancels again. For 3 out of 100,000, one would multiply up a number with 456,574 digits, only to divide it away. There is a way that never leaves the size of the answer.

Write two functions.

`choose(n, k)` returns the number of ways to choose $k$ of $n$ things, as an exact `int`, without computing a factorial of $n$.

`chance(numbers, drawn, right)` is about a lottery that draws `drawn` out of `numbers`. You have marked `drawn` numbers. Return the probability that exactly `right` of them are among those drawn, as a `float`.

### Example

The lottery with 6 out of 49: three right ones come about once in 57 tickets, and six about once in 14 million.

```python
print(choose(5, 2), choose(49, 6))
print(choose(100_000, 3))
print(round(chance(49, 6, 3), 5), chance(49, 6, 6))
```

```text output
10 13983816
166661666700000
0.01765 7.151123842018516e-08
```

### Rules

- $n$ and $k$ are whole numbers from 0 on. If $k > n$, there is no way, so the answer is 0.
- `choose` is exact for numbers of any size. A division with `/` is not, beyond 16 digits.
- `chance` also has to work when the counts are larger than any float, as for 1000 out of 2000.
- Do not use `math.comb`, `math.perm` or `math.factorial`.

### Hints

<details>
<summary>Hint 1: write it out and cancel</summary>

Write $\frac{7!}{3!\,4!}$ in full. What is left above the line and below it? How many factors are there on each side?

</details>

<details>
<summary>Hint 2: always a whole number</summary>

Multiply with one factor from above, then divide by one from below. In which order do you take the factors below, so that every division comes out even? Choosing 1 of $n$, then 2 of $n$, then 3 of $n$ …

</details>

<details>
<summary>Hint 3: the ticket</summary>

Your marks are `drawn` numbers. From how many of them do the right ones come, and from how many others do the rest of the drawn numbers come?

</details>

## Theory

### From k to k + 1

After canceling, there are $k$ factors on each side:

$$\binom{n}{k} = \frac{n}{1} \cdot \frac{n-1}{2} \cdot \frac{n-2}{3} \cdots \frac{n-k+1}{k}$$

After the first $i$ of these fractions, the value is $\binom{n}{i}$, a count. So it is a whole number after every step, if one multiplies first and then divides.

One can also see the step directly. Choose $i$ of $n$ things, then one more of the $n - i$ that are left. Each set of $i + 1$ things is reached in $i + 1$ ways, since any of its members can be the last one. Hence $\binom{n}{i+1} = \binom{n}{i} \cdot \frac{n-i}{i+1}$.

### The lottery

All $\binom{N}{d}$ draws are equally likely. Those with exactly $r$ right numbers contain $r$ of your $d$ marks and $d - r$ of the other $N - d$ numbers. Both choices are free of each other, so the counts multiply:

$$P = \binom{d}{r} \binom{N-d}{d-r} \Big/ \binom{N}{d}$$

## Explanation

Choosing the 98 to keep out of 100 is the same as choosing the 2 to leave out: $\binom{n}{k} = \binom{n}{n-k}$. Taking the smaller of the two saves nearly all of the work.

In Python, whole numbers have no upper limit, and dividing two huge ones with `/` gives a correct float as long as the quotient fits. `float(a) / float(b)` does not: `choose(1000, 500)` still fits into a float, and `choose(2000, 1000)` does not. NumPy's whole numbers have 64 bits and overflow without a word from $\binom{67}{33}$ on.

If only the logarithm is needed, as in [likelihoods](math-likelihood-estimation), one uses the function `lgamma`, for which $\ln n! = \text{lgamma}(n + 1)$.

## Afterwards

<details>
<summary>How do you compute $\binom{n}{k}$ without large factorials?</summary>

Multiply the $k$ fractions $\frac{n}{1} \cdot \frac{n-1}{2} \cdots$, always the factor above first and then the division. Every value on the way is a whole number.

</details>

<details>
<summary>Why is $\binom{n}{k} = \binom{n}{n-k}$?</summary>

Choosing what to take also chooses what to leave.

</details>

<details>
<summary>A box holds $N$ things, $d$ of them marked. You draw $d$. How likely are exactly $r$ marked ones?</summary>

$\binom{d}{r} \binom{N-d}{d-r} / \binom{N}{d}$: the good draws divided by all draws.

</details>
