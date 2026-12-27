---
name: research-bahdanau-additive-scores
title: "Score every word for every word"
tags: [attention, translation]
difficulty: Intermediate
---

## Statement

In 2014, translation networks squeezed a whole sentence into one vector and wrote the translation from it. Long sentences did not fit. Bahdanau, Cho and Bengio let the network look back instead: before it writes a word, it scores every word of the source for how much it matters now. This was the first attention, and its score is a small network:

$$e_{ij} = v \cdot \tanh(W s_i + U h_j)$$

Here $s_i$ is the state of the writing network at step $i$, and $h_j$ is the vector of source word $j$.

Write `additive_scores(s, H, W, U, v)`. It scores one state or a whole row of them:

| array | shape |
|---|---|
| `s` | `(d_s,)` or `(I, d_s)` |
| `H` | `(J, d_h)` |
| `W`, `U` | `(a, d_s)`, `(a, d_h)` |
| `v` | `(a,)` |
| result | `(J,)` for one state, `(I, J)` for `I` states |

The matrices have the shape of the formula: they stand on the left of a vector.

### Example

Two states and three words, with vectors of a single number. A score is $\tanh(s + h)$, so it is 0 where the two cancel.

```python
s, H = np.array([[0.0], [-2.0]]), np.array([[0.0], [1.0], [2.0]])
one = np.array([[1.0]])
print(additive_scores(s, H, one, one, np.array([1.0])).round(3))
print(additive_scores(s[1], H, one, one, np.array([1.0])).round(3))
```

```text output
[[ 0.     0.762  0.964]
 [-0.964 -0.762  0.   ]]
[-0.964 -0.762  0.   ]
```

### Rules

- `d_s`, `d_h`, `a`, `I` and `J` may all differ, and two of them may be equal by chance.
- Row `i` of the result is what you get for the state `s[i]` alone.
- No loop. Nothing that is passed in is changed.

### Hints

<details>
<summary>Hint 1: a matrix on the left of a row of vectors</summary>

$W s$ is written for one column vector. The states are the rows of `s`. Which product gives $W s_i$ as row $i$, for all rows at once?

</details>

<details>
<summary>Hint 2: a sum for every pair</summary>

After the products you have `(I, a)` and `(J, a)`. The sums for all pairs have the shape `(I, J, a)`. Where does the first array need another axis, so that broadcasting does this?

</details>

<details>
<summary>Hint 3: one state without a second case</summary>

`x[..., None, :]` puts an axis before the last one, however many axes there are. What does it make of `(a,)`, and what of `(I, a)`?

</details>

## Explanation

The states become `(I, 1, a)` and the source `(J, a)`. Added, they give `(I, J, a)`: one hidden layer for each pair. The product with `v` takes the last axis away.

Without the additional axis, `(I, a) + (J, a)` fails if `I` and `J` differ. If they are equal it does not fail: it adds state 0 to word 0, state 1 to word 1, and gives a single score for each pair on the diagonal. A test with equal lengths would see only a wrong shape, and code that sums over the result would see nothing.

The hidden layers of all pairs are in memory at once, `I * J * a` numbers. A dot product of all pairs never builds such an array, and that is the main reason why it has replaced this score.

`H @ U.T` stays the same for the whole translation. The authors computed it once for each sentence and added the state of each step.

## Afterwards

<details>
<summary>Which problem did the first attention solve?</summary>

Translation networks had to put a whole sentence into one vector of fixed length, and long sentences lost their beginning. With attention, the network looks back at all source words before each word that it writes.

</details>

<details>
<summary>You add `(I, a)` and `(J, a)` and want every pair. What has to happen first?</summary>

One of them needs an axis of length 1 in the right place: `(I, 1, a) + (J, a)` gives `(I, J, a)`.

</details>
