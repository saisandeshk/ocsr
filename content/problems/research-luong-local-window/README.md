---
name: research-luong-local-window
title: Look only near the expected place (Luong's attention)
tags: [attention, translation]
difficulty: Intermediate
---

## Statement

"The dog saw the cat." When the translator writes its fourth word, it looks back for the matching English one, and there are two candidates: "the" and "the". Their vectors are nearly the same, so ordinary attention looks at both, half and half. A person would know which one is meant: the second, because the translation has got that far.

*Local attention* adds this thought. Beside comparing the words, it expects a place $p$ in the sentence and looks only around it. The state of the writer is $h$, $(d_t,)$, and the words read are the rows of $H$, $(S, d_s)$.

1. Each word $s$ gets a score, $h\, W\, H_s^\top$, with a learned matrix $W$ of the shape $(d_t, d_s)$. Without a matrix, it is the plain dot product $h \cdot H_s$.
2. Only the words with $|s - p| \le D$ are looked at. A softmax over their scores gives $a_s$.
3. The further a word lies from $p$, the less it counts:

$$\alpha_s = a_s \cdot \exp\!\left( -\frac{(s - p)^2}{2 \sigma^2} \right), \qquad \sigma = D / 2$$

All other words have $\alpha_s = 0$. The context is $\sum_s \alpha_s H_s$.

- `expected_place(h, W_p, v_p, S)` returns $p = S \cdot \sigma(v_p \cdot \tanh(h W_p))$ as a `float`, where $\sigma(\cdot)$ is here the logistic function. `W_p` is $(d_t, k)$ and `v_p` is $(k,)$.
- `local_attention(h, H, p, D, W=None)` returns the pair of the context, $(d_s,)$, and the weights $\alpha$, $(S,)$.

### Example

Five words. The first and the fourth are "the", with the same vector. A very large $D$ is the same as looking everywhere.

```python
the, dog, saw, cat = np.eye(4)
H = np.array([the, dog, saw, the, cat])
h = 3 * the
for D in (1000, 2):
    context, weights = local_attention(h, H, p=3.2, D=D)
    print(f"D = {D:4}:", *weights.round(3))
print(round(expected_place(h, np.eye(4), np.array([0.6, 0, 0, 0]), 5), 2))
```

```text output
D = 1000: 0.465 0.023 0.023 0.465 0.023
D =    2: 0.0 0.0 0.022 0.891 0.033
3.22
```

### Rules

- $p$ need not be a whole number, and can lie anywhere from 0 to $S$. At least one word lies within the distance $D$.
- After step 3, the weights are *not* divided by their sum again. It may be below 1.
- Scores may be large. Nothing overflows.
- No loop over the words. Nothing that is passed in gets changed.

### Hints

<details>
<summary>Hint 1: words that are left out</summary>

If a score is $-\infty$, what is its share after a softmax? With `np.where` you can put it there before the softmax, and the arrays keep their length.

</details>

<details>
<summary>Hint 2: a softmax that does not overflow</summary>

Subtract the largest score first. It has to be the largest one of those that are still in.

</details>

## Theory

### Three ways to compare

A score has to compare a state of the writer with a word of the reader.

| name | score | what it needs |
| --- | --- | --- |
| dot | $h \cdot H_s$ | both have the same length and speak the same language |
| general | $h\, W H_s^\top$ | a matrix, which translates one into the other |
| concat | $v \cdot \tanh([h, H_s]\, W)$ | a small network for each pair, [as in the first paper on attention](lm-additive-attention) |

With the matrix, the two networks are free to have vectors of different length and different meaning. It costs $d_t \cdot d_s$ weights, and all words are still scored by one matrix product. When transformers multiply [queries with keys](seq-attention-scaled-dot-product), it is the second line of this table: $h W_q$ and $H W_k$ give $h\, (W_q W_k^\top) H^\top$.

### Why the bell and not only the window

A window alone has a hard edge. If $p$ moves a little, a word falls in or out, and in between nothing changes. So there would be no gradient that says "a bit further to the right". The bell depends on $p$ at every point, and this is how $p$ is learned.

## Explanation

The scores outside of the window become $-\infty$, so the softmax gives them exactly 0 and the shares inside add up to 1. If the window came *after* a softmax over all words, the shares inside would add up to less, and a strong word far away would take weight from those that are looked at.

The paper used $D = 10$ and the general score. Local attention brought 0.9 points of BLEU over global attention for English to German, on top of saving work: 21 words are compared, however long the text is.

The idea is the ancestor of the [sliding window](txf-modern-sliding-window-attention) in today's language models. There the place is not guessed, it is always the last few thousand words.

## Afterwards

<details>
<summary>What does Luong's general score add to the dot product?</summary>

A learned matrix between the two vectors. They may then have different lengths and mean different things.

</details>

<details>
<summary>How does local attention choose the words that it looks at?</summary>

It predicts a place in the sentence from the state of the writer, takes the words within a fixed distance, and gives those close to the place more weight.

</details>

<details>
<summary>Why does local attention multiply with a bell curve around the expected place?</summary>

The result then changes smoothly with the place, so there is a gradient by which the place can be learned.

</details>
