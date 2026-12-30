---
name: code-ldpc-beliefs
title: Bits that convince each other, close to Shannon's limit (LDPC codes)
tags: [information theory, codes, probability, graphs]
difficulty: Mastery
---

## Statement

A channel flips each bit with the probability $f$. Shannon proved in 1948 that you can repair practically all errors in a long message up to $f = 11\%$, even if half of what you send is data. He did not say how. The codes in Wi-Fi and in 5G come close to such a limit, with an idea from 1960: many small checks, and bits that change their minds until all checks agree.

A *check* is a group of $d$ bits whose sum is even in every word that is sent. The array `checks`, `(m, d)`, holds the numbers of the bits in each check. What one knows about a bit is one number, its *belief*

$$L = \ln \frac{P(\text{bit is } 0)}{P(\text{bit is } 1)}$$

A large positive $L$ is a sure 0, a large negative one a sure 1, and $L = 0$ says that nothing is known. Write three functions.

- `channel_beliefs(received, f)` returns the belief in each bit after a look at the received bit alone, `(n,)`. Zeros and ones are sent equally often.
- `from_checks(messages)` takes the beliefs in the bits of each check, `(m, d)`, and returns what the check says about each of its bits, `(m, d)`. Since the sum is even, a bit equals the sum of the others. So entry $(c, j)$ depends on all entries of row $c$ *except* $j$:

$$A_{cj} = 2 \operatorname{artanh} \prod_{k \ne j} \tanh \frac{M_{ck}}{2}$$

- `decode(checks, beliefs, rounds)` returns `(word, total, done)`. At first each bit sends its belief `beliefs[i]` to all of its checks, and `total` is `beliefs`. In each round, all checks answer. Then `total[i]` is `beliefs[i]` plus all answers to bit $i$, and to each of its checks bit $i$ sends its `total[i]` *without the answer of this check*. The bit in `word` is 1 where `total` is negative. The rounds end as soon as `word` fulfills all checks.

### Example

Three checks of three bits, and bit 2 has flipped. Then 12,000 bits, each in three checks of six bits. More and more of them are flipped, and at a sharp border the decoder gives up.

```python
checks = np.array([[0, 1, 2], [2, 3, 4], [4, 5, 0]])
beliefs = channel_beliefs(np.array([0, 0, 1, 0, 0, 0]), 0.1)
print(beliefs.round(2), from_checks(beliefs[checks])[0].round(2))
word, total, done = decode(checks, beliefs, rounds=10)
print(word, total.round(2), done)

rng = np.random.default_rng(0)
checks = random_checks(12_000, rng)
for f in (0.05, 0.07, 0.08, 0.09, 0.10):
    received = (rng.random(12_000) < f).astype(int)
    word, _, done = decode(checks, channel_beliefs(received, f), rounds=100)
    wrong = received.sum()
    print(f"{f:.2f}: {wrong:4} wrong, {word.sum():4} after {done:3} rounds")
```

```text output
[ 2.2  2.2 -2.2  2.2  2.2  2.2] [-1.52 -1.52  1.52]
[0 0 0 0 0 0] [2.2  0.68 0.84 0.68 2.2  3.71] 1
0.05:  613 wrong,    0 after   6 rounds
0.07:  836 wrong,    0 after  14 rounds
0.08:  962 wrong,    0 after  31 rounds
0.09: 1043 wrong,  675 after 100 rounds
0.10: 1215 wrong, 1093 after 100 rounds
```

The word that was sent has only zeros here. The decoder treats all words of the code alike, so that is no advantage for it.

### Rules

- `word` is an array of the integers 0 and 1. A `total` of 0 counts as the bit 0.
- `done` is the number of rounds in which the checks have answered. It is 0 if the signs of `beliefs` fulfill all checks already. After `rounds` rounds, the result is returned as it is, whether the checks are fulfilled or not.
- Beliefs can be exactly 0, for a bit that got lost, and 1,000 and more. The formula with $\tanh$ rounds to 1 and becomes infinite then. The right answer is an ordinary number, and `from_checks` has to find it without a warning of NumPy about overflow, a division by 0 or an invalid value.
- $0 < f < 1$ and $d \ge 2$. All checks have the same number of bits, and no bit is twice in one check. A bit can be in any number of checks.
- 12,000 bits with 7% of them flipped have to be decoded in less than 3 seconds. A loop over the $d$ places in a check is fine, one over the checks is too slow.
- Nothing that is passed in is changed.

### Hints

<details>
<summary>Hint 1: two bits first</summary>

If you know the beliefs $a$ and $b$ in two bits, what is the belief in their sum? It is

$$\ln \frac{1 + e^{a + b}}{e^a + e^b}$$

Take the largest exponent out of the sum above the line, and out of the sum below it. What is left is a part with signs and a minimum, and two small corrections that cannot overflow. The sum of five bits is then four calls of this function.

</details>

<details>
<summary>Hint 2: all except one</summary>

A division by the own factor fails when it is 0. Compute for each place the belief in the sum of all bits before it, from left to right, and in the sum of all bits after it, from right to left. Then join the two. What is the belief in an empty sum?

</details>

<details>
<summary>Hint 3: the round in arrays</summary>

`beliefs[checks]` is the first table of messages, `(m, d)`. To add up the answers for each bit, `np.bincount` takes weights. The new table is again an array that is indexed with `checks`, minus something of the shape `(m, d)`.

</details>

## Theory

### What a check says

Let bit $k$ be 1 with the probability $p_k$. The mean of $(-1)^{\text{bit}}$ is $1 - 2p_k$, and with $p_k = 1 / (1 + e^{L_k})$ this is

$$1 - 2p_k = \frac{e^{L_k} - 1}{e^{L_k} + 1} = \tanh \frac{L_k}{2}$$

The sign $(-1)^{\text{sum}}$ is the product of the signs, and for independent bits the mean of a product is the product of the means. So the belief $A$ in the sum of the other bits has $\tanh(A/2) = \prod \tanh(L_k / 2)$. That is the formula. One bit about which nothing is known gives the factor 0, and the check says nothing.

### Why a bit leaves out the answer of the check

What independent sources say about a bit is multiplied as probabilities, so it is added as beliefs. But the sources have to be independent. If a bit told a check what it has heard from that same check, the check would take its own words for news. So each message has only what came from elsewhere.

If the checks and bits form no circle, all messages come from separate parts of the graph, and after enough rounds `total` is exactly the belief given everything that was received. A real code has circles. But in a large random graph most of them are long, and for many rounds the messages are nearly independent.

## Explanation

The code is random. `random_checks` puts the bits into groups of six, three times, in three random orders. This is the construction of Robert Gallager, from around 1960. Computers were too slow to use it, and it was nearly forgotten until the 1990s. There are half as many checks as bits, so at least half of the bits carry data.

The border is sharp. For very long codes of this kind it lies at $f = 8.4\%$. Below it, the errors die out, and above it, the decoder gets stuck. Between 8.4% and 11% there are two kinds of loss: these codes cannot repair all that a perfect code could, and this decoder does not find all that they could repair. With bits in different numbers of checks, chosen with care, the gap closes almost completely.

The usual mistake is to send `total` back without subtracting the answer. It works for small amounts of noise, and the border moves down without any other sign of a fault.

The code does not care what kind of channel it is. If a receiver measures a voltage and is unsure about some bits, they get a small belief. If a packet is lost, its bits get 0. Only the first function changes. Chips often keep only the part with the signs and the minimum in the answer of a check, and replace the corrections by a constant factor. That costs little and needs no logarithms.

The [code of Hamming](code-seven-bits) names the wrong bit with one computation. That needs structure in the code. Here a random code is decoded by local talk, and the work for one round grows only in proportion to the length.

## Afterwards

<details>
<summary>What does a check tell one of its bits?</summary>

How likely the sum of the other bits is to be 0 or 1. If nothing is known about one of the others, the check says nothing at all.

</details>

<details>
<summary>Why does a bit not send a check what it has heard from this check?</summary>

The check would count its own statement as new evidence. Beliefs may be added only if they come from independent sources.

</details>

<details>
<summary>When are the beliefs of the decoder exact?</summary>

When the graph of bits and checks has no circles, and after enough rounds. In a long random code most circles are long, and the beliefs are good enough for many rounds.

</details>
