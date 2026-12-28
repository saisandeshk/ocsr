---
name: problem-167-attention-weighted-sum
title: A dictionary that answers with a mix
tags: [attention, softmax]
difficulty: Beginner
---

## Statement

A dictionary in Python wants the exact key. Ask for `"rivers"` where `"river"` is stored, and you get an error. Imagine one that is more patient: it compares your question with *all* keys, and answers with a mix of all values, most of it from the keys that fit best. This is attention, before anything is learned.

Questions, keys and values are vectors. How well a key fits is the dot product with the question.

- `look_up(query, keys, values, sharpness=1.0)` takes a question $(d,)$, keys $(n, d)$ and values $(n, m)$. The weights are a softmax over all keys, $w_i \propto e^{\,\text{sharpness}\, \cdot\, q \cdot k_i}$, and the answer is $\sum_i w_i v_i$, $(m,)$. Return the pair `(answer, weights)`.
- `each_looks_at_all(x)` takes the words of a text, $(T, d)$. Every word asks the text it stands in, with itself as the question, and the words are the keys and the values at the same time. Return the new words, $(T, d)$.

### Example

Three stored colors. A question between red and orange gets a mix of both. The sharper the comparison, the more it is like an ordinary dictionary.

```python
keys = np.array([[1.0, 0.0], [0.8, 0.6], [-1.0, 0.0]])   # red, orange, blue
values = np.array([[255.0, 0, 0], [255, 165, 0], [0, 0, 255]])
for sharpness in (0.0, 1.0, 5.0, 100.0):
    answer, weights = look_up(np.array([0.9, 0.2]), keys, values, sharpness)
    print(f"{sharpness:5}  {weights.round(2)}  {answer.round()}")
```

```text output
  0.0  [0.33 0.33 0.33]  [170.  55.  85.]
  1.0  [0.47 0.45 0.08]  [235.  74.  20.]
  5.0  [0.57 0.43 0.  ]  [255.  70.   0.]
100.0  [1. 0. 0.]  [255.   0.   0.]
```

### Rules

- `sharpness` is at least 0 and can be 10,000 without an overflow.
- If several keys fit equally well, they get the same weight.
- Nothing that is passed in is changed.

### Hints

<details>
<summary>Hint 1: one matrix product for each step</summary>

`keys @ query` compares the question with all keys at once. `weights @ values` mixes all rows of the values at once.

</details>

<details>
<summary>Hint 2: numbers that are too large</summary>

$e^{1000}$ is too large for a float. The weights stay the same if you take the same number off every score. Which one makes sure that no exponent is above 0?

</details>

<details>
<summary>Hint 3: a text asks itself</summary>

The second function can call the first one for each word. Or it does all of them in one step, with a table of scores $(T, T)$ whose rows add up to 1.

</details>

## Theory

### From a sharp to a soft answer

With a sharpness of 0, every key fits equally, and the answer is the mean of all values. With a very large one, the best key gets all of the weight, and the answer is its value. In between, the answer changes *smoothly* with the question. That is the reason for the detour: from an ordinary dictionary, no gradient can say how to ask better. Here it can.

### What happens to a text

In "the bank of the river", the vector for "bank" asks the text. "River" fits it better than "of" does, so the new "bank" is the old one with a good piece of "river" in it. Each word becomes itself, seen in its surroundings.

But the words ask with what they are, and not with what they need. Whether two words belong together depends on more than their likeness: a verb looks for its subject, which is nothing like a verb. That is why the next step gives each word [three vectors](seq-attention-scaled-dot-product) made by learned matrices: what it looks for, what it can be found by, and what it has to give.

## Explanation

The weights add up to 1, so the answer lies between the values: no number of it can be larger than the largest one stored. Attention mixes, it does not invent.

A word always fits itself well, because $x \cdot x$ is its squared length. So without learned matrices, long vectors mostly look at themselves.

In the real thing, the sharpness is $\frac{1}{\sqrt d}$. Dot products of long vectors get large by themselves, and this brings them back to a size at which the softmax still answers softly.

## Afterwards

<details>
<summary>What does attention have in common with a dictionary, and what is different?</summary>

A question is compared with keys and gets values. But all keys take part, each with a weight, and the answer is a mix. So it changes smoothly with the question and can be learned.

</details>

<details>
<summary>What comes out if all keys fit a question equally well?</summary>

The mean of all values. The weights are the same for all.

</details>
