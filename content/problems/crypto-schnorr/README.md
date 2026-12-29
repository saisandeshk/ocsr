---
name: crypto-schnorr
title: Prove that you know it, and show nothing of it (Schnorr)
tags: [cryptography, proofs, number theory]
difficulty: Advanced
---

## Statement

To log in with a password, you show the password. Whoever sees it can log in as you. It can be done better: prove that you *know* a secret number, in a way that would convince anybody and helps nobody. A signature with a modern key is such a proof.

All of it takes place in a *group*, given by three numbers `p`, `q` and `g`. Both `p` and `q` are primes, and $g$ has the powers $g^0, g^1, \dots, g^{q-1}$ modulo $p$, all different, with $g^q = 1$. The secret is a number $x$ below $q$. Everybody knows $y = g^x \bmod p$, and for large numbers nobody can find $x$ from it. A proof takes three steps:

1. The prover draws a random *nonce* $k$ below $q$ and sends the *commitment* $t = g^k \bmod p$.
2. The verifier answers with a random *challenge* $c$.
3. The prover sends the *response* $s = (k + c\,x) \bmod q$.

The verifier accepts if $g^s = t \cdot y^c$ modulo $p$. Write four functions. A proof is the tuple `(t, c, s)`.

- `respond(secret, nonce, challenge, group)` returns $s$.
- `verify(public, proof, group)` returns whether the proof is accepted for $y$ = `public`.
- `extract(one, two, group)` gets two accepted proofs with the same commitment and different challenges. It returns the secret.
- `simulate(public, challenge, response, group)` knows no secret. It returns an accepted proof with this challenge and this response.

The last two seem to contradict the purpose. They are the reason why it works.

### Example

The powers of 4 modulo 23 are a group with $q = 11$. The secret is 7.

```python
group = Group(p=23, q=11, g=4)
public = pow(4, 7, 23)
commitment = pow(4, 5, 23)
one = (commitment, 3, respond(7, 5, 3, group))
two = (commitment, 9, respond(7, 5, 9, group))
print(public, one, two)
print(verify(public, one, group), verify(public, (commitment, 4, one[2]), group))
print(extract(one, two, group))
print(simulate(public, 3, 4, group), simulate(public, 3, 10, group))
```

```text output
8 (12, 3, 4) (12, 9, 2)
True False
7
(12, 3, 4) (1, 3, 10)
```

The first simulated proof is the very one that the owner of the secret gave.

### Rules

- `verify` also returns `False` if `public` or the commitment is not in the group. A number $z$ is in it if $1 \le z < p$ and $z^q = 1$ modulo $p$.
- `extract` raises a `ValueError` if the two commitments differ, or if the challenges are the same modulo $q$. It need not check whether the proofs are accepted.
- Challenges are whole numbers from 0 to $q - 1$, and so are the responses that `respond` returns.
- The numbers can have 60 bits and more, so $g^s$ must not be computed by $s$ multiplications.

### Hints

<details>
<summary>Hint 1: powers and inverses</summary>

`pow(a, b, m)` computes $a^b \bmod m$ in a few steps for large $b$, and `pow(a, -1, m)` is the number that gives 1 when it is multiplied by $a$. In the exponent one computes modulo $q$, and with the powers themselves modulo $p$.

</details>

<details>
<summary>Hint 2: two equations, two unknowns</summary>

Write down $s$ for both proofs. The nonce $k$ is the same in both. What is left if you subtract one from the other?

</details>

<details>
<summary>Hint 3: from the end to the beginning</summary>

The verifier checks $g^s = t \cdot y^c$. If $c$ and $s$ are fixed already, which $t$ makes this true? The real prover cannot do this, since they have to send $t$ before they know $c$.

</details>

## Theory

### Why the owner is accepted

$g^s = g^{k + cx} = g^k \cdot (g^x)^c = t \cdot y^c$. That $s$ is taken modulo $q$ changes nothing, because $g^q = 1$.

### Why nobody else is

Suppose somebody can give the right response to two different challenges after the same commitment. Then `extract` computes the secret from their two answers. So whoever could do that knows the secret, or could find it on the spot. And whoever cannot do it has at most one challenge that they can answer, and among $q$ possible ones it comes up with a chance of $1/q$.

### Why the proof shows nothing

In a real proof, $c$ is random, and $s$ is random too, since $k$ is. The commitment follows from the two. `simulate` begins with random $c$ and $s$ and computes the same commitment. So its proofs have exactly the same distribution as the real ones, and it does not know the secret. Whatever a listener learns from watching proofs, they could have learned by making some at home. This property is called *zero knowledge*. It holds here for a verifier who draws the challenge honestly.

The two do not contradict each other. What convinces the verifier is not the tuple `(t, c, s)`, which anybody can make, but the *order* in which its numbers came.

## Explanation

The arithmetic is short, and almost every mistake is the wrong modulus: $s$, $c$ and $x$ live in the exponent and are taken modulo $q$, while $t$ and $y$ are taken modulo $p$. With small numbers, some of these mistakes go unnoticed in one example out of a few.

The check that a number is in the group looks like a formality. Without it, someone can send numbers from outside for which the equation has other solutions than the intended ones. Real libraries had such gaps.

A signature is the same proof without a verifier. The challenge is a hash of the commitment and the message, so nobody can choose it, and the order is kept. Ed25519, which SSH keys use, is built this way.

`extract` then becomes a danger. A signer who uses one nonce for two messages has published the secret, and one division finds it. This happened to the signatures of a game console in 2010: its number was the same each time. Ed25519 therefore computes the nonce as a hash of a secret part of the key and the message, and leaves nothing to chance.

## Afterwards

<details>
<summary>How can a proof convince somebody if anybody can make one that looks the same?</summary>

By the order. The commitment comes first, and then the challenge. Whoever makes a proof without the secret has to choose the challenge first and compute the commitment from it.

</details>

<details>
<summary>What happens if a signer uses the same nonce for two messages?</summary>

There are two equations with the same two unknowns, the nonce and the secret. Their difference gives the secret key.

</details>

<details>
<summary>How does one argue that a prover really knows the secret?</summary>

Whoever can answer two different challenges to the same commitment gives away the secret with the two answers. So being able to answer means knowing it.

</details>
