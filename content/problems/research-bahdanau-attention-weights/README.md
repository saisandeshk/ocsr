---
name: research-bahdanau-attention-weights
title: "Weights over the real words only"
tags: [attention, padding]
difficulty: Intermediate
---

## Statement

The scores of an attention become weights through a softmax. In a batch, the sentences have different lengths, and the short ones are filled up. A softmax does not know that. It gives the filling a share, and each real word gets less.

Write `attention_weights(scores, real=None)`. `scores` has the shape `(..., J)` and any number of axes before the last. `real` has booleans, fits the scores, and is `True` for a real word:

$$\alpha_j = \frac{e^{s_j}}{\sum_{k \text{ real}} e^{s_k}} \;\text{ for a real word,}\qquad \alpha_j = 0 \;\text{ otherwise}$$

Without `real`, all words are real. There is one more case, and it does come up: a row without any real word, such as an empty sentence at the end of a batch. All its weights are 0.

### Example

Two sentences with room for three words. The first has two, and its third score is the largest of all, but it belongs to no word. The second sentence is empty.

```python
scores = np.array([[0.0, np.log(3.0), 50.0], [1.0, 2.0, 3.0]])
real = np.array([[True, True, False], [False, False, False]])
print(attention_weights(scores, real).round(2))
print(attention_weights(scores[1]).round(2))
```

```text output
[[0.25 0.75 0.  ]
 [0.   0.   0.  ]]
[0.09 0.24 0.67]
```

### Rules

- The weights of a row add up to 1, or are all 0 if no word is real.
- The scores of the filling have no influence, however large they are. They may be `inf` or `nan`.
- Scores may be large. Nothing overflows, and NumPy gives no warning.
- `real` may have fewer axes than `scores`: one of shape `(J,)` counts for all rows.
- `scores` and `real` stay as they were.

### Hints

<details>
<summary>Hint 1: a word that is not there</summary>

Which score gives a word the weight 0? Put it in the place of the filling first, and let the softmax do the rest.

</details>

<details>
<summary>Hint 2: the empty row</summary>

The usual softmax subtracts the largest score of the row. What is the largest score of an empty row, after the first step? What is $-\infty - (-\infty)$?

</details>

<details>
<summary>Hint 3: two repairs</summary>

An empty row needs help twice: when its largest score is subtracted, and when it is divided by its sum. In both places you can put in a number that does no harm. `np.where` helps with the first, `np.divide` with its arguments `out` and `where` with the second.

</details>

## Explanation

The filling gets the score $-\infty$ first, so whatever stood there is gone, `nan` too. Multiplying the scores with the mask would leave a score of 0 there, and $e^0$ is 1 and not 0.

In an empty row the largest score is $-\infty$, and subtracting it from itself gives `nan`. So the shift is replaced by 0 in that case. After `exp` the row holds only zeros and its sum is 0. `np.divide` leaves these places alone, and the zeros of `out` remain.

Many programs skip this case. If they are lucky, their rows are never empty. If not, one empty row turns the loss into `nan`, and with the next step all parameters of the network. The `nan` appears far away from its cause, and such a search takes long.

A common trick puts $-10^9$ in place of $-\infty$. Then an empty row gives even weights over the filling, without any warning. That does not break the training, but the result is a mean of vectors that mean nothing.

## Afterwards

<details>
<summary>What must happen to the scores of padding before a softmax?</summary>

They become $-\infty$. A 0 would not do, because $e^0 = 1$ still takes a share.

</details>

<details>
<summary>Why does a softmax over a row that is hidden completely give `nan`?</summary>

All its scores are $-\infty$. Subtracting the largest one gives $-\infty + \infty$, and dividing by the sum gives $0 / 0$. Both are `nan`.

</details>
