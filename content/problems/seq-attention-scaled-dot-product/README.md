---
name: seq-attention-scaled-dot-product
title: "Attention: a lookup by degrees"
tags: [transformers, attention]
difficulty: Intermediate
---

## Statement

In *the bank of the river*, the vector for *bank* should take something from *river*. Attention lets every position of a text take from the others, and decide by itself from which ones and how much.

A dictionary finds the one key that equals your query and gives you its value. Attention does it by degrees: it compares the query with **every** key, turns the scores into weights, and gives you the mean of all values with these weights.

Write `scaled_dot_product_attention(query, key, value, mask=None)`. It returns `(output, weights)`:

$$W = \operatorname{softmax}\!\left(\frac{Q K^\top}{\sqrt{d_k}} + M\right) \qquad \text{output} = W V$$

| array | shape | |
|---|---|---|
| `query` | `(..., T_q, d_k)` | what each position looks for |
| `key` | `(..., T_k, d_k)` | what each position can be found by |
| `value` | `(..., T_k, d_v)` | what each position has to give |
| `mask` | fits `(..., T_q, T_k)` | is added to the scores, `-inf` hides a key |
| `weights` | `(..., T_q, T_k)` | each row adds up to 1 |
| `output` | `(..., T_q, d_v)` | |

`softmax_last_axis` is there for you: it is what you wrote in [softmax over the last axis](seq-attention-softmax-last-axis).

### Example

One query and three keys. The vectors have four numbers, so the scores are divided by 2 and become 1, 0 and 1. The first and the third value share most of the weight. Then the mask hides the third.

```python
q = np.array([[2.0, 0, 0, 0]])
k = np.array([[1.0, 0, 5, 0], [0, 1, 0, 0], [1, 0, 0, 7]])
v = np.array([[10.0, 0], [0, 10], [30, 0]])
for mask in (None, np.array([[0, 0, -np.inf]])):
    output, weights = scaled_dot_product_attention(q, k, v, mask)
    print(weights.round(3), output.round(2))
```

```text output
[[0.422 0.155 0.422]] [[16.89  1.55]]
[[0.731 0.269 0.   ]] [[7.31 2.69]]
```

### Rules

- There may be any number of axes before the last two: none, a batch, a batch with heads. All of them are computed at once.
- `T_q` and `T_k` may differ, and so may `d_k` and `d_v`.
- The mask is added after the division. It may hold other numbers than 0 and `-inf`.
- Nothing that is passed in is changed.

### Hints

<details>
<summary>Hint 1: every query with every key</summary>

You want the dot product of row `i` of `query` with row `j` of `key`, for all `i` and `j`. For two matrices that is one matrix product, if one of them is turned round.

</details>

<details>
<summary>Hint 2: turn only the last two axes</summary>

`key.T` reverses all axes, so for a batch it brings the batch to the end. Which function of NumPy exchanges two axes that you name?

</details>

<details>
<summary>Hint 3: which number is d_k</summary>

It is the length of the vectors that are multiplied, the last axis of `query`. The number of keys and the length of the values have nothing to do with it.

</details>

## Theory

### Where the square root comes from

Take a query and a key whose numbers are independent, with mean 0 and variance 1. Each product $q_i k_i$ then has mean 0 and variance 1 too, and a sum of $d_k$ of them has the variance $d_k$:

$$\operatorname{Var}(q \cdot k) = \sum_{i=1}^{d_k} \operatorname{Var}(q_i k_i) = d_k$$

So the scores spread like $\sqrt{d_k}$. With 64 numbers they are about 8 apart, and $e^8$ is near 3000: one key takes all the weight. Dividing by $\sqrt{d_k}$ brings the spread back to 1, whatever the length of the vectors is.

A softmax that gives one key everything is not only a poor mean. Its derivative is $p_i (1 - p_i)$, which is close to 0 at both ends, so a layer that starts there learns slowly.

## Explanation

The code follows the formula. `np.swapaxes(key, -2, -1)` turns the last two axes and leaves all others alone, so the same lines serve a sentence, a batch and a batch with heads.

The mask is added to the scores and not multiplied with the weights. A weight that is set to 0 afterwards leaves a row that adds up to less than 1. And the hidden key had a part in the denominator already, so something of it is still in the other weights.

There is nothing to learn in this function. In a network, `query`, `key` and `value` come from three linear layers, and those learn what to look for and what to offer.

`torch.nn.functional.scaled_dot_product_attention` computes the same output. It gives you no weights, because its fast versions never have all of them in memory at the same time. For its mask, floats are added as here, and booleans mean `True` for "may look".

### Complexity

- Time: $O(T_q \cdot T_k \cdot (d_k + d_v))$ for each sequence.
- Space: $O(T_q \cdot T_k)$ for the weights. For a text that looks at itself, twice the length means four times the memory.

## Afterwards

<details>
<summary>Why are the scores divided by $\sqrt{d_k}$?</summary>

A dot product of two random vectors with $d_k$ numbers has the variance $d_k$. Without the division, long vectors give scores so far apart that one key takes all the weight, and then hardly any gradient passes.

</details>

<details>
<summary>What shape do the weights have, and what adds up to 1?</summary>

`(..., T_q, T_k)`, a row for each query. Each row adds up to 1 over the keys.

</details>

<details>
<summary>Which shapes must agree among query, key and value?</summary>

Query and key have vectors of the same length, and there are as many keys as values. The number of queries and the length of the values are free.

</details>
