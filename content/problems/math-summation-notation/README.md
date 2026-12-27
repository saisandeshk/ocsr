---
name: math-summation-notation
title: Every pair, in a single pass
tags: [math, sums, sigma-notation]
difficulty: Beginner
---

## Statement

A formula with a $\sum$ is a loop. Below it stands where the index starts, above it the last value that it takes, and behind it what is added each time:

$$\sum_{k=a}^{b} f(k) = f(a) + f(a+1) + \dots + f(b)$$

Two of them in a row are a loop inside a loop. Here is one that recommender systems compute, the sum of the products of all pairs:

$$P = \sum_{i=1}^{n-1}\ \sum_{j=i+1}^{n} x_i x_j$$

For 100,000 numbers, these are five billion products. With the rules of arithmetic, one pass over the numbers is enough.

Write two functions.

`sigma(f, low, high)` is the single sum, with both ends included. `f` takes one whole number.

`pair_sum(x)` returns $P$ for a list of numbers `x`, in one pass.

### Example

The sum of the first four squares, and then all pairs of 1, 2, 3, 4: once by the formula, with a sigma inside a sigma, and once in one pass.

```python
x = [1, 2, 3, 4]
print(sigma(lambda k: k * k, 1, 4))
print(sigma(lambda i: sigma(lambda j: x[i - 1] * x[j - 1], i + 1, 4), 1, 3))
print(pair_sum(x))
```

```text output
30
35
35
```

### Rules

- A sum from 5 to 4 has no terms, and is 0. So is the sum over the pairs of one number, or of none.
- `pair_sum` makes at most 5 multiplications for each number of the list.
- Whole numbers give the exact whole number, also when it is larger than $2^{53}$.
- `x` is not changed.

### Hints

<details>
<summary>Hint 1: take out what stays the same</summary>

In the inner sum, $x_i$ is the same in every term. What is left when you pull it out? Or turn it around: for a fixed $j$, which numbers is $x_j$ multiplied by?

</details>

<details>
<summary>Hint 2: what you need to remember</summary>

Walk through the list from the left. When you arrive at $x_j$, you need the sum of all numbers before it. How do you get it without adding them up again?

</details>

## Theory

### Two ways to the short form

Each pair has a later number. Sort the pairs by it, and pull the later number out:

$$P = \sum_{j=2}^{n} x_j \Big(\sum_{i=1}^{j-1} x_i\Big)$$

The bracket is the running sum, and it grows by one number with every step. So one multiplication for each number is enough.

The other way starts from the square of the whole sum. In $(x_1 + \dots + x_n)^2$, each number is multiplied by each. Every pair is in there twice, once in each order, and every number once with itself:

$$\Big(\sum_i x_i\Big)^2 = \sum_i x_i^2 + 2P$$

## Explanation

The loop keeps two numbers: what the pairs add up to so far, and the running sum. The order of the two lines matters. If the running sum is updated first, each number is also multiplied by itself.

The formula with the squares, $P = \frac{1}{2}\big((\sum x)^2 - \sum x^2\big)$, takes one line in NumPy. Written with `/ 2`, it turns a whole number into a float, which has only 53 bits. With floats, it subtracts two large numbers, and if the pairs add up to little, few good digits are left.

*Factorization machines*, a kind of recommender, use exactly this step. They want to add up something for all pairs of millions of features, and with the short form the work grows with the number of features and not with its square.

Python's `range(low, high)` stops one before `high`, while a sigma includes it. This is the most frequent mistake when a formula becomes a loop.

## Afterwards

<details>
<summary>How many terms does the sum from $k = 3$ to $k = 10$ have, and how do you write the loop in Python?</summary>

Eight, since both ends count. `range(3, 11)`.

</details>

<details>
<summary>How do you add up the products of all pairs without going through the pairs?</summary>

Multiply each number by the sum of all numbers before it, and keep that sum running. Or take the square of the whole sum, subtract the sum of the squares, and halve it.

</details>

<details>
<summary>What is a sum without any terms?</summary>

0, the number that a running total starts from.

</details>
