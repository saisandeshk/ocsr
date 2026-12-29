---
name: numbers-weights-on-both-sides
title: Four weights for everything up to 40 (balanced ternary)
tags: [math, number systems, place value]
difficulty: Beginner
---

## Statement

You have a scale with two pans and may choose four weights. With 1, 2, 4 and 8 on one side you can weigh everything up to 15. With 1, 3, 9 and 27 you get up to 40, because a weight may also stand on the other side, next to the thing itself. Then it counts negative.

That is a way to write numbers. The places are worth 1, 3, 9, 27 and so on, and each digit is $-1$, $0$ or $1$:

$$n = d_0 + 3 d_1 + 9 d_2 + 27 d_3 + \dots, \qquad d_i \in \{-1, 0, 1\}$$

For example, $5 = 9 - 3 - 1$ has the digits $-1, -1, 1$, from the lowest place up. No sign is needed for negative numbers, since they have digits like all others. Write three functions.

- `digits(n)` returns the digits of a whole number `n` as a list, the one for $3^0$ first.
- `value(digits)` returns the number that such a list stands for.
- `weigh(n)` returns two lists for a thing of the weight `n`: the weights that stand next to it, and the weights on the other pan. The scale is balanced then.

### Example

The digits of some numbers, and how to weigh something of 25 grams.

```python
for n in (1, 2, 3, 4, 5, -5, 40):
    print(n, digits(n))
print(weigh(25))
print(value([0, 0, 0, 1, -1]))
```

```text output
1 [1]
2 [-1, 1]
3 [0, 1]
4 [1, 1]
5 [-1, -1, 1]
-5 [1, 1, -1]
40 [1, 1, 1, 1]
([3], [1, 27])
-54
```

25 and 3 on one pan are as heavy as 1 and 27 on the other.

### Rules

- The last digit of a list is never 0. The list for 0 is empty, and `value([])` is 0. `value` also takes lists that end with zeros.
- `n` may be negative in `digits`. In `weigh` it is 1 or more.
- `weigh` uses each of the weights 1, 3, 9, 27, … at most once. Both lists are in increasing order.
- `n` may have hundreds of digits. Use whole numbers only.

### Hints

<details>
<summary>Hint 1: the lowest digit</summary>

All other places are worth a multiple of 3. So $d_0$ leaves the same remainder as $n$ when it is divided by 3. Which of $-1$, $0$ and $1$ is it for a remainder of 2?

</details>

<details>
<summary>Hint 2: and the others</summary>

Take the lowest digit away and divide by 3. This leaves no remainder. What you have then is a smaller number of which you need the digits. When are you done?

</details>

<details>
<summary>Hint 3: from digits to pans</summary>

$25 = 27 - 3 + 1$ can be read as $25 + 3 = 27 + 1$. Which digits lead to which side?

</details>

## Theory

### Why each number has exactly one way

The remainder of $n$ by 3 is 0, 1 or 2, and the three digits leave 0, 1 and 2, in the order $0, 1, -1$. So there is exactly one choice for $d_0$. After that, $(n - d_0)/3$ is a whole number, closer to 0 than $n$, and the same holds for it. So the digits are determined one after the other, and it ends.

### How far four weights reach

With $k$ places the largest number is $1 + 3 + \dots + 3^{k-1} = \frac{3^k - 1}{2}$, for $k = 4$ that is 40. There are $3^4 = 81$ lists of four digits, and 81 numbers from $-40$ to $40$, and each of these numbers has exactly one list. No other four weights can do better: each weight has three places to be in, on either pan or on the table, so there are at most 81 results.

## Explanation

Python's `%` gives 0, 1 or 2 for a negative number as well, and `//` fits to it. In C, `-5 % 3` is `-2`, and the same program would be wrong there. `(n + 1) % 3 - 1` turns 0, 1, 2 into 0, 1, $-1$ in one expression.

This system has two properties that decimal numbers lack. The sign is the highest digit, so to turn $n$ into $-n$ one flips all digits. And if you cut off the last digits, you have *rounded* and not cut: what is left out is at most $\frac{3^k - 1}{2}$ of $3^k$, so less than one half. There are no ties.

In 1958 a computer was built in Moscow that worked with these three digits, the Setun. About fifty of them were made. The digits $-1$, $0$ and $1$ are back today in language models whose weights take no other values, since multiplying by them needs no multiplication.

## Afterwards

<details>
<summary>How are 2 and −2 written with the digits −1, 0 and 1 for the places 1, 3, 9, …?</summary>

2 = 3 − 1 and −2 = −3 + 1. All digits change their sign, and nothing else.

</details>

<details>
<summary>How do you find the lowest digit of a number in any number system?</summary>

It is the digit that leaves the same remainder when divided by the base. Take it away, divide by the base, and go on.

</details>

<details>
<summary>Why can four weights not weigh more than 40 different things on a scale with two pans?</summary>

Each weight is left, right or on the table, which makes 81 ways. One of them is empty, and the others come in pairs that are mirror images.

</details>
