---
name: field-share-a-secret
title: Five people, and any three can open the safe (Shamir's secret sharing)
tags: [fields, polynomials, cryptography]
difficulty: Intermediate
---

## Statement

The key of a safe should not lie with one person, who may get lost or be bribed. Five people get a number each. Any three of them together can compute the key. Any two together know nothing at all about it, however long they compute. The whole method is one polynomial and the fact that one can divide modulo a prime.

All numbers are remainders modulo a prime $p$. To share the secret $s$ so that $k$ people are needed, throw $k - 1$ random numbers $c_1, \dots, c_{k-1}$, the *coins*, and take the polynomial

$$f(x) = s + c_1 x + c_2 x^2 + \dots + c_{k-1} x^{k-1} \pmod p$$

Person number $i$ gets the point $(i, f(i))$. Write three functions.

- `shares(secret, coins, people, p)` returns the list of the points $(1, f(1)), \dots, (\text{people}, f(\text{people}))$.
- `through(points, p)` gets $k$ points with different $x$ and returns the coefficients of the only polynomial with a degree below $k$ that goes through all of them, the constant one first. The secret is `through(points, p)[0]`.
- `alibi(points, secret, p)` gets $k - 1$ points and any claimed secret. It returns coins with which this secret would have led to exactly these points.

### Example

Three of five are enough. Two of them hold numbers that fit to the secret 42 as well as to any other.

```python
points = shares(1234, [166, 94], 5, 1613)
print(points)
print(through([points[4], points[0], points[2]], 1613))
two = points[:2]
print(alibi(two, 42, 1613), shares(42, alibi(two, 42, 1613), 5, 1613)[:2] == two)
```

```text output
[(1, 1494), (2, 329), (3, 965), (4, 176), (5, 1188)]
[1234, 166, 94]
[341, 1111] True
```

### Rules

- $p$ is a prime number, in the tests up to $2^{127} - 1$. All given numbers lie between 0 and $p - 1$, and there are fewer people than $p$.
- All results are of the type `int`, between 0 and $p - 1$. `shares` returns pairs `(x, y)` as tuples.
- `through` returns exactly as many coefficients as there are points, even if the last ones are 0. The points come in any order, there is at least one, and $x = 0$ is allowed.
- In `alibi` no point has $x = 0$. The list of points can be empty, and then the result is empty too.

### Hints

<details>
<summary>Hint 1: a polynomial that is 0 at all points except one</summary>

A product of factors $(x - x_j)$ is 0 at all $x_j$. Leave one factor out and divide by a number, so that the value at the remaining point becomes 1. How do you put the polynomial together from such parts?

</details>

<details>
<summary>Hint 2: dividing modulo p</summary>

`pow(a, -1, p)` gives the number that turns into 1 when multiplied by $a$.

</details>

<details>
<summary>Hint 3: the alibi</summary>

The secret is the value of the polynomial at $x = 0$. So a claimed secret is one more point.

</details>

## Theory

### One polynomial through k points

*There is one.* For the points $(x_1, y_1), \dots, (x_k, y_k)$ take

$$f(x) = \sum_i y_i \prod_{j \ne i} \frac{x - x_j}{x_i - x_j}$$

The product is 1 at $x_i$ and 0 at all other given places. The denominators are not 0, and modulo a prime every number except 0 has a reciprocal. This is where one needs a field.

*There is only one.* If $f$ and $g$ both fit, then $f - g$ has $k$ zeros and a degree below $k$. In a field, a product is 0 only if one of the factors is 0. So one can split off a factor $(x - x_j)$ for each zero, and a polynomial that is not 0 has at most as many zeros as its degree. Therefore $f - g = 0$.

### Why two know nothing

Let $k - 1$ people put their points together. For every possible secret $s'$ add the point $(0, s')$. Now there are $k$ points, and by the theorem there is exactly one polynomial through them. That is, for each of the $p$ possible secrets there is exactly one choice of coins that leads to the points they see. All choices of coins are equally likely, so all secrets are as likely as they were before.

This is not a matter of computing time. The information is not there.

## Explanation

Modulo a number that is not a prime, the method breaks. Modulo 10 and with the points at $x = 1$ and $x = 3$, two polynomials of degree 1 may differ by $5x + 5$, which is 0 at both places. Then the secret is not determined by two points.

With the usual numbers and no modulus, it would leak. If all coins are positive, a person who sees $f(1) = 1500$ knows that the secret is below 1500.

It is as safe as [the pad that is used once](crypto-perfect-secrecy), and for the same reason: every message fits to what the other side sees. Adi Shamir published it in 1979 on two pages. One can also exchange the shares: throw new coins for the secret 0 and add the new shares to the old ones. The key stays the same, and stolen old shares become worthless.

## Afterwards

<details>
<summary>How does one share a secret so that any k people can recover it?</summary>

Take a random polynomial of degree at most k − 1 with the secret as its constant term, modulo a prime. Each person gets its value at another place.

</details>

<details>
<summary>Why do k − 1 shares say nothing about the secret?</summary>

For every possible secret there is exactly one polynomial that fits to these shares. All of them are equally likely.

</details>

<details>
<summary>Why does the modulus have to be a prime number?</summary>

One has to divide by the differences of the x. Modulo a prime, every number except 0 has a reciprocal.

</details>
