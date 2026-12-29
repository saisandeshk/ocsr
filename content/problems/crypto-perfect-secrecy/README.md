---
name: crypto-perfect-secrecy
title: A coded text that says nothing (perfect secrecy)
tags: [cryptography, probability]
difficulty: Beginner
---

## Statement

Somebody listens on the line and sees only coded texts. When is a cipher so good that the listener learns nothing at all, however long they compute? Shannon gave the answer in 1949: when every message leads to each coded text with the same chance. The coded text then looks the same whatever was said.

You measure how far a cipher is from this. A cipher here is a function `encrypt(key, message)`, and the key is drawn from a list `keys`, each entry with the same chance.

- `ciphertexts(encrypt, keys, message)` returns a dictionary: each coded text that can come out for this message, with its chance as a `Fraction`.
- `leak(encrypt, keys, messages)` compares every two of the messages and returns the largest distance between their dictionaries, as a `Fraction`. The distance between the messages $a$ and $b$ is

$$\Delta(a, b) = \frac{1}{2} \sum_c \big|P(c \mid a) - P(c \mid b)\big|,$$

where $P(c \mid a)$ is the chance that $a$ becomes the coded text $c$. The sum goes over all $c$ that come out for at least one of the two.

A leak of 0 is perfect secrecy. A leak of 1 means that there are two messages that the listener can always tell apart.

### Example

The cipher moves each letter on by a number from the key, and begins the key again when it is used up. The first line has a key as long as the message. In the second, one number has to do for both letters. The third makes its key from a random byte with a remainder.

```python
def shift(key, message):
    return "".join(
        chr((ord(m) - 97 + key[i % len(key)]) % 26 + 97)
        for i, m in enumerate(message)
    )

pairs = [(a, b) for a in range(26) for b in range(26)]
single = [(a,) for a in range(26)]
bytes_mod_26 = [(byte % 26,) for byte in range(256)]
print(leak(shift, pairs, ["no", "ok", "aa"]))
print(leak(shift, single, ["no", "ok", "aa"]))
print(leak(shift, bytes_mod_26, ["a", "n", "z"]))
print(ciphertexts(shift, [(0,), (1,), (1,), (2,)], "a"))
```

```text output
0
1
1/64
{'a': Fraction(1, 4), 'b': Fraction(1, 2), 'c': Fraction(1, 4)}
```

### Rules

- A key that stands in the list twice is drawn twice as often. The list has at least one key.
- A coded text that cannot come out for a message is not in its dictionary.
- Coded texts can be anything that can be the key of a dictionary: strings, numbers, bytes, tuples.
- With fewer than two messages, the leak is 0.
- All results are exact fractions, and no floats.

### Hints

<details>
<summary>Hint 1: count first</summary>

Encrypt the message once with every key, and count how often each coded text comes out. What do you divide the counts by?

</details>

<details>
<summary>Hint 2: texts that only one message can give</summary>

If a coded text comes out for $a$ and never for $b$, its chance for $b$ is 0, and it still counts in the sum. Which set do you walk through, so that none is missing?

</details>

## Theory

### What the distance means

The listener knows that one of two messages was sent, each with chance $\frac{1}{2}$, sees $c$, and says which. The best they can do is to name the message for which $c$ is more likely. They are then right with the chance

$$\sum_c \tfrac{1}{2} \max\big(P(c \mid a), P(c \mid b)\big) = \tfrac{1}{2} + \tfrac{1}{2} \Delta(a, b),$$

because the larger of two numbers is half their sum plus half their difference. So the leak is what the coded text adds to a blind guess. No computer changes that: it is a bound on every method.

### Why there must be as many keys as messages

Take a coded text $c$ that can come out. Each key turns $c$ back into one message only. So with fewer keys than messages, there is a message $b$ that no key makes out of $c$: $P(c \mid b) = 0$. Whoever sees $c$ can cross $b$ off, and the secrecy is not perfect. For texts of $n$ letters, that is a key of $n$ letters, new for each text.

## Explanation

The cipher with a random key as long as the text is the *one-time pad*. It is perfect, and hardly anyone can use it: both sides need a secret key as long as everything they will ever say. Used twice, it is broken. The second line of the example shows it with two letters: the difference between them survives, so `"aa"` always becomes a double letter and `"no"` never does.

The third line is a mistake from real programs. A byte has 256 values, and 26 does not divide 256. Four of the letters come up for 9 bytes and the others for 10. The leak is $\frac{1}{64}$, for a cipher that looks right to the eye. The remedy is to draw again when the byte is 234 or more, because $234 = 9 \cdot 26$. Python's `secrets.randbelow` throws values away in the same manner.

Exact fractions matter here. With floats, a perfect cipher can come out as `1e-17`, and the question is whether it is 0.

The ciphers in daily use have a short key and are not perfect in this sense. They rely on a weaker promise: nobody can find the difference with a reasonable amount of work. [A game with two messages](crypto-cpa-game) says exactly what that means.

## Afterwards

<details>
<summary>When does a cipher have perfect secrecy?</summary>

When each coded text has the same chance for every message. Then seeing it changes nothing about what one believes was sent.

</details>

<details>
<summary>Why can a cipher with a key of 128 bits not be perfect for long messages?</summary>

It has fewer keys than there are messages. Trying all keys on one coded text gives at most $2^{128}$ messages, and all others are ruled out.

</details>

<details>
<summary>What goes wrong if one makes a random letter with "random byte modulo 26"?</summary>

256 is not a multiple of 26, so some letters are more likely than others. Draw again when the byte is 234 or larger.

</details>
