---
name: seq-embeddings-combine-token-positional
title: Dog bites man, or the other way round
tags: [transformers, embeddings, attention]
difficulty: Beginner
---

## Statement

"The dog bites the man" and "the man bites the dog" have the same words. For attention alone, they are the same sentence: each word looks at all others, and nothing says who stands where. So the place has to be put into the vectors, before the first layer. The usual way is as plain as can be: every place has a vector too, and one adds the two.

- `combine_embeddings(token_embeddings, positional_embeddings)` adds the vector of its place to each word. The words are $(B, T, d)$, or $(T, d)$ for a single text, and the places $(T, d)$. The result has the shape of the words.
- `summary(x)` lets the words of one text $(T, d)$ look at each other and returns the mean of what comes out, $(d,)$. The word at place $t$ becomes a mix of all words, with weights that add up to 1:

$$w_{ts} = \frac{e^{x_t \cdot x_s / \sqrt d}}{\sum_{r} e^{x_t \cdot x_r / \sqrt d}} \qquad\qquad y_t = \sum_s w_{ts}\, x_s$$

  The summary is the mean of all $y_t$.

### Example

Without places, both sentences have the same summary. With them, they are different.

```python
rng = np.random.default_rng(0)
dog, bites, man = rng.normal(size=(3, 4))
places = rng.normal(size=(3, 4))
one, other = np.array([dog, bites, man]), np.array([man, bites, dog])
print(np.abs(summary(one) - summary(other)).max().round(6))
one, other = combine_embeddings(np.array([one, other]), places)
print(np.abs(summary(one) - summary(other)).max().round(2))
```

```text output
0.0
0.17
```

### Rules

- If the number of words and the number of places are not the same, `combine_embeddings` raises a `ValueError`. That includes a single place.
- Scores of `summary` can be in the hundreds without an overflow.
- Nothing that is passed in is changed.

### Hints

<details>
<summary>Hint 1: NumPy is too helpful</summary>

An array $(1, d)$ can be added to one of $(T, d)$: NumPy gives the same row to all. Here that would be a mistake that nobody notices. Compare the lengths first.

</details>

<details>
<summary>Hint 2: all scores at once</summary>

The dot products of all words with all words are one matrix product. Along which axis do the weights have to add up to 1?

</details>

## Theory

### Why the order is lost

Swap two words of the input. The scores are the same numbers in another order, so each word gets the same weights for the same partners. Every $y$ stays what it was and only stands in another row. And a mean does not care about the order of the rows. No matter how many such layers follow each other, the result cannot tell the two sentences apart.

This is not a flaw of the formula. It is what makes attention so flexible: it also works for sets, for atoms in a molecule, for users in a network. The order is something that a text has, and so it has to be given along.

### Why adding is enough

It looks as if adding would mix up word and place for good. One could also put them side by side, as a vector with $2d$ numbers. But the first thing that happens to the vector is a multiplication with a matrix, and

$$W \begin{bmatrix} x \\ p \end{bmatrix} = W_1 x + W_2 p$$

is again a sum. In a space with hundreds of directions, the model can use some of them for the word and others for the place, and learn both so that they do not get in each other's way.

## Explanation

The addition works for a whole batch because the last two axes agree. NumPy gives every text the same vectors for its places.

In the first transformer, the word vectors were multiplied by $\sqrt d$ before the addition, so that the places do not drown them out. Many models have kept this without needing it.

Newer models put the place [into the comparison](seq-embeddings-rope) of two words and leave the vectors alone. The question that has to be answered is the same.

## Afterwards

<details>
<summary>Why does a transformer need to be told the places of the words?</summary>

Attention computes the same for every order of its input. Without places, sentences with the same words in another order would be the same.

</details>

<details>
<summary>Why can one add the vector of the place to that of the word, instead of putting them side by side?</summary>

The next layer multiplies with a matrix. For two vectors side by side, that is also a sum, of two products. Nothing is lost by adding before.

</details>
