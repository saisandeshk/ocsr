---
name: crypto-cpa-game
title: "Two messages, one is encrypted. Which one? (chosen plaintexts)"
tags: [cryptography, proofs]
difficulty: Intermediate
---

## Statement

"This cipher is secure" says nothing until one says against whom, and what counts as broken. Cryptography answers with a game. The adversary may have any texts encrypted that they like. Then they hand in two messages of their choice, get one of them back in code, and say which one it is. If nobody does noticeably better than a coin, the cipher keeps its promise.

You write the game, and an adversary for it.

- `play(scheme, adversary, rng)` plays once and returns `True` if the adversary is right. It draws a key with `rng.bytes(16)` and then a bit $b$ with `rng.integers(2)`. Then it calls `adversary(ask, challenge)`, which returns its guess, 0 or 1. You make both arguments, they are functions:
  - `ask(message)` returns `scheme(key, message, rng)`. It can be called as often as one likes.
  - `challenge(m0, m1)` returns the same for $m_b$, that is `m0` if $b = 0$ and `m1` if $b = 1$.
- `advantage(scheme, adversary, games, rng)` plays that many games and returns $|2w - 1|$, where $w$ is the share of games that were won. A coin has about 0, and somebody who always knows has 1.
- `remember(asks)` returns an adversary. It takes two different messages `m0` and `m1` of the same length, at most 32 bytes. It asks for `m0` so many times, and then calls the challenge. If the result is among the answers it has seen, it says 0, and otherwise 1.

### Example

`with_nonce(bits)` is given. It returns a scheme that draws a *nonce* for each message, a random number of so many bits, and makes a fresh pad from the key and this number. With 0 bits, the nonce is always the same.

```python
rng = np.random.default_rng(0)
for bits, asks in ((0, 1), (8, 1), (8, 64), (16, 64)):
    won = advantage(with_nonce(bits), remember(asks), 2000, rng)
    print(f"{bits:2} bits, {asks:2} asked: {won:.2f}, at most {asks / 2**bits:.3f}")
```

```text output
 0 bits,  1 asked: 1.00, at most 1.000
 8 bits,  1 asked: 0.03, at most 0.004
 8 bits, 64 asked: 0.24, at most 0.250
16 bits, 64 asked: 0.03, at most 0.001
```

The number at the end of each line is what a proof allows. The first cipher is lost after a single question. With 8 bits, more questions help. The two values of 0.03 are the noise of 2,000 games: a coin shows up to about 0.04.

### Rules

- A new key and a new bit for each game. The scheme gets the `rng` of the game.
- `challenge` can be used once in a game. A second call raises a `ValueError`, and so do two messages of different lengths.
- `play` returns a `bool`, `advantage` a `float`.
- `remember` knows nothing of the scheme. It compares whole results with `==`.

### Hints

<details>
<summary>Hint 1: functions inside a function</summary>

`ask` and `challenge` need the key and the bit, and the adversary must not see either. Define both inside `play`: they can then use its variables, and the adversary only gets the two functions.

</details>

<details>
<summary>Hint 2: once and no more</summary>

`challenge` has to know whether it was called before. An inner function cannot set a variable of the outer one without `nonlocal`. A list that something is added to does it as well.

</details>

<details>
<summary>Hint 3: a function that makes an adversary</summary>

`remember(asks)` returns a function with the arguments `ask` and `challenge`. When is each of the two messages encrypted, and which of them is worth remembering?

</details>

## Theory

### What the proof says

The scheme makes its pad with a function of the key and the nonce. Suppose for a moment that this function gave true random bytes for each new nonce. Then there are two cases.

If the nonce of the challenge has not come up before, its pad is random and used for nothing else. That is [a one-time pad](crypto-perfect-secrecy), and the adversary can only toss a coin.

If it has come up before, assume the worst: the adversary wins. Each of the $q$ questions has met this nonce with chance $2^{-n}$, so that happens with a chance of at most $q / 2^n$.

Together, the adversary wins with at most $\frac{1}{2} + \frac{1}{2} \cdot \frac{q}{2^n}$, which is an advantage of at most

$$\frac{q}{2^n}.$$

The real function is not random. If an adversary did better with it than this bound by a noticeable amount, one could use them to tell the function from a random one. So the promise about the cipher is as good as the promise about the function. This is what a proof in cryptography is: not "nobody can break it", but "whoever breaks this has also broken that".

### How close the simple adversary comes

`remember` wins every game with $b = 1$, and with $b = 0$ those in which the nonce comes up again. Its advantage is the chance of that: $1 - (1 - 2^{-n})^q$. For $n = 8$ and $q = 64$ this is 0.22, and the bound is 0.25. The proof gives away little.

## Explanation

The first line of the example holds for every scheme without randomness, whatever is inside. If the same message always gives the same coded text, one question decides the game. So the strength of the function does not help: a secure cipher *must* give different results for the same message. The best known offender is a block cipher that is used on each block by itself (the mode called ECB), where equal blocks of a picture stay equal.

A common mistake in `play` is to draw the bit when `challenge` is called. The chances stay the same, but an adversary that never calls it would leave the game without a bit. Another is to use one key for all games. Then an adversary that remembers things from one game to the next has an advantage that it does not have in the real definition.

The number of bits has consequences. The mode AES-GCM usually takes nonces of 96 bits. If they are drawn at random, NIST allows at most $2^{32}$ messages with one key, so that the chance of any two being equal stays below $2^{-32}$. Whoever sends more has to change the key, or count the nonces up.

In this game the adversary may only have things encrypted. In a stronger one they may also have texts decrypted, all but the challenge. Our scheme loses that one: flip a bit of the challenge, ask for its message, and flip the bit back.

## Afterwards

<details>
<summary>Why can no cipher without randomness or a counter win this game?</summary>

The adversary has a message encrypted, and then uses the same one in the challenge. The same message gives the same coded text, and one comparison tells which one it was.

</details>

<details>
<summary>What does it mean that a cipher is "proven secure"?</summary>

That whoever wins the game against it can be used to break something else, which is believed to be hard, such as telling its inner function from a random one. The proof moves the trust, it does not replace it.

</details>

<details>
<summary>A nonce of 96 random bits: why should one not send any number of messages with one key?</summary>

With each message the chance grows that two nonces are the same, and then two messages share a pad.

</details>
