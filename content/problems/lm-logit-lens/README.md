---
name: lm-logit-lens
title: "Logit lens: the answer after each layer"
tags: [interpretability, residual-stream, transformers, llm]
difficulty: Intermediate
---

## Statement

All layers of a transformer write into one vector per position, the residual stream. The model reads its next word from that vector only once, after the last layer: it applies [RMSNorm](txf-block-rmsnorm), then multiplies with the unembedding matrix $W_U$. Nothing stops you from reading it after every layer. This is the logit lens. It shows what the model would say if it stopped there, and so at which depth it finds its answer.

$$\text{lens}_l = \text{RMSNorm}(h_l)\; W_U$$

$h_l$ is the stream at one position after layer $l$. There are `L` layers, the stream has `d` numbers, and the vocabulary has `V` words.

- `logit_lens(resid, W_U, norm_weight, eps=1e-6)` takes the streams `(L, d)`, the matrix `(d, V)` and the gain of the norm `(d,)`. It returns the logits of every layer, `(L, V)`.
- `target_rank_by_layer(logits, target)` returns for each layer how many words have a larger logit than the word `target`, as integers `(L,)`. Rank 0 is the first place.
- `settled_at(logits)` returns the first layer from which on the top word stays what it is after the last layer, as an `int`.

`rmsnorm_forward(x, gamma, eps)` is there for you.

### Example

Five layers and three words. The final answer is word 0. It is in first place after layer 1, loses it again, and holds it from layer 3 on.

```python
resid = np.array([[0.2, 0.1], [2.0, -0.5], [1.0, 1.0],
                  [3.0, -1.0], [9.0, -2.0]])
W_U = np.array([[1.0, 0.0, 1.0],
                [0.0, 1.0, 1.0]])
logits = logit_lens(resid, W_U, np.ones(2))
print(logits.round(2))
print(target_rank_by_layer(logits, 0))
print(settled_at(logits))
```

```text output
[[ 1.26  0.63  1.9 ]
 [ 1.37 -0.34  1.03]
 [ 1.    1.    2.  ]
 [ 1.34 -0.45  0.89]
 [ 1.38 -0.31  1.07]]
[1 0 1 0 0]
3
```

### Rules

- A word with an equal logit does not push the target back.
- The answer that counts is the one after the last layer, right or wrong. If it holds from the first layer on, `settled_at` returns 0.
- What is passed in stays as it was.

### Hints

<details>
<summary>Hint 1: what the model does at the end</summary>

After the last layer, the model does two things with the stream. What changes if you do them with `L` streams at once?

</details>

<details>
<summary>Hint 2: count instead of sorting</summary>

A rank needs no sorted list. Compare the whole row with one number in it, and count.

</details>

<details>
<summary>Hint 3: look from the end</summary>

The first layer with the right answer is not what you want: the answer may get lost again. Which layer is the last one with a different answer?

</details>

## Explanation

The norm must not be left out. The stream grows from layer to layer, since every layer adds to it. Without the norm, the logits of late layers would be larger only because of that, and the gain, which weighs the features, would be missing.

Ranks are easier to compare between layers than logits or probabilities. They do not change when all logits of a row are multiplied by the same number.

`settled_at` finds the last layer that disagrees and adds one. A search for the first layer that agrees gives 1 in the example, where the answer still gets lost once.

The lens is a rough tool. The matrix $W_U$ is trained for the last stream only, and in early layers the same feature can point in a slightly different direction. In some models, the lens shows nonsense there for this reason. The tuned lens repairs it: for each layer, a small linear map is trained that turns the stream into what the end of the model expects.

## Afterwards

<details>
<summary>What does the logit lens do?</summary>

It treats the stream after an early layer as if it were the last one: final norm, then unembedding. The result is what the model would say if it stopped there.

</details>

<details>
<summary>Why can the logit lens be read at all?</summary>

Because layers add to the stream and do not replace it. All of them write into the same space, the one that the unembedding reads.

</details>

<details>
<summary>Why may the lens be wrong in early layers?</summary>

The unembedding was trained for the last stream only. In early layers, a feature can be there already and point in another direction.

</details>
