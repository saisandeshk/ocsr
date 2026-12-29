---
name: hwsec-masking
title: Split a secret so that no wire knows it (masking)
tags: [security, side channels, circuits]
difficulty: Intermediate
---

## Statement

A chip draws a little more current when a wire carries a 1. Whoever holds a probe close to a bank card can see that, and if the wire carries a bit of the key, the key is lost. One cannot make a chip that draws no current. But one can see to it that no single wire carries anything about the secret.

For that, each secret bit $a$ is split into two *shares*: a random bit $a_1$, and $a_0 = a \oplus a_1$. Each of them alone is a coin toss. Only both together are the secret, $a = a_0 \oplus a_1$. The chip then has to compute with the shares and never put them together, not on any wire in between.

A circuit is a list of gates, tuples `("xor", i, j)` or `("and", i, j)`. Its wires are numbered. First come the inputs, and each gate adds the next wire, with the result for the wires `i` and `j`.

- `wires(gates, inputs)` returns the values of all wires, 0 or 1, as a list: the inputs, and then one for each gate.
- `leaky(gates, secrets, randoms)` returns the numbers of all wires that say something about the secrets, in increasing order. The inputs are two shares for each secret and then the random bits: $a_0, a_1, b_0, b_1, \dots, r_0, r_1, \dots$ A wire is leaky if its chance to be 1 is not the same for all values of the secrets. The second share of each secret and all random bits are fair coins.
- `masked_and()` returns the gates of a circuit for $c = a \wedge b$, for the inputs $a_0, a_1, b_0, b_1, r$ (wires 0 to 4). The last two wires are the shares of the result, $c_0 \oplus c_1 = a \wedge b$. No wire is leaky.

### Example

A circuit for $a \oplus b$ needs no random bit. The second circuit puts the shares of $a$ together before it computes with them.

```python
masked_xor = [("xor", 0, 2), ("xor", 1, 3)]
print(wires(masked_xor, [1, 0, 1, 1]), leaky(masked_xor, 2, 0))
careless = [("xor", 0, 1), ("and", 4, 2), ("and", 4, 3)]
print(wires(careless, [1, 0, 1, 1]), leaky(careless, 2, 0))
print(leaky(masked_and(), 2, 1))
```

```text output
[1, 0, 1, 1, 0, 1] []
[1, 0, 1, 1, 1, 1, 1] [4, 5, 6]
[]
```

The second circuit gets the right result, and three of its wires give something away.

### Rules

- `wires` works for any number of inputs, `leaky` for one secret or more and any number of random bits. Together there are at most 12 inputs.
- A gate uses only wires that exist before it. `i` and `j` may be the same wire.
- `masked_and()` uses only the two kinds of gates and at most 12 of them.
- The lists that are passed in stay as they were.

### Hints

<details>
<summary>Hint 1: try all coins</summary>

For fixed secrets, go through all values of the second shares and the random bits with `itertools.product`. Count for each wire how often it is 1. What do you compare the counts with?

</details>

<details>
<summary>Hint 2: four products</summary>

$(a_0 \oplus a_1) \wedge (b_0 \oplus b_1)$ can be multiplied out like $(x + y)(u + v)$. Each of the four products uses one share of each secret. Is any of them leaky by itself?

</details>

<details>
<summary>Hint 3: where the random bit comes in</summary>

The four products have to be added up, and most sums of two of them are leaky. What happens to a wire if $r$ is added to it? And how does $r$ disappear again from $c_0 \oplus c_1$?

</details>

## Theory

### The order of the additions

The four products are $a_0 b_0$, $a_0 b_1$, $a_1 b_0$ and $a_1 b_1$. Each is 1 with the chance $\frac{1}{4}$, whatever the secrets are, since $a_i$ and $b_j$ are two independent coins.

Now add two of them: $a_1 b_0 \oplus a_1 b_1 = a_1 (b_0 \oplus b_1) = a_1 b$. This is always 0 for $b = 0$, and a coin for $b = 1$. The wire is leaky, though the circuit is correct.

With a random bit that is used nowhere else, this cannot happen: $r \oplus x$ is a fair coin for every $x$ that does not depend on $r$. So begin the sum with $r$, and add the products to it one by one. Each partial sum contains $r$ and is a coin. The other output is $a_0 b_0 \oplus r$. In $c_0 \oplus c_1$, the $r$ occurs twice and cancels.

The addition may be done in any order on paper. Here the brackets decide whether the secret is safe.

### What two probes see

Whoever watches both wires $a_0$ and $a_1$ knows $a$. Against $d$ probes one needs $d + 1$ shares, and the masked `and` then has $(d + 1)^2$ products and $d(d + 1)/2$ random bits. In practice nobody touches single wires. One measures the current of the whole chip, with noise, and combines the shares by computation. The number of measurements that this needs grows exponentially with the number of shares. That is what one pays the additional gates for.

## Explanation

`leaky` is a proof and not a test: it goes through all cases. For one gate this is possible. For a whole cipher one proves that masked gates may be put together, or lets a program go through the circuit piece by piece.

The circuit in the solution comes from a paper by Ishai, Sahai and Wagner of 2003, which also gave the rule for any number of shares.

Two things are hard in practice. A program is not a circuit, and a compiler that knows that `^` may be done in any order will do it in the shortest way, with the leaky sum. And in hardware, a gate does not wait for all its inputs. For a tiny moment, it may show the sum without the $r$ that has not arrived yet. These *glitches* broke masked chips that were correct on paper, and there are special constructions with registers in between.

The random bits have to be fresh for each use. If two gates share one, the $r$ cancels in their sum as well.

This is the same idea as [the one-time pad](crypto-perfect-secrecy): a share is a coded text, and the other one is its key.

## Afterwards

<details>
<summary>What is masking, and against what does it help?</summary>

A secret is split into shares, each of which is random by itself. A measurement that sees one value inside the chip then learns nothing about the secret.

</details>

<details>
<summary>Why is a masked "and" harder than a masked "xor"?</summary>

For xor, each share is computed by itself. For and, one needs products of shares with different numbers, and their sums give something away unless a fresh random bit is added first.

</details>

<details>
<summary>Why can a compiler break a masked program without changing its result?</summary>

It may change the order of the additions. The result stays, and a value in between can now depend on the secret.

</details>
