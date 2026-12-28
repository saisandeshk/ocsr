---
name: production-multimodal-unified-retrieval
title: Pictures and texts in one search (the modality gap)
tags: [retrieval, embeddings, multimodal]
difficulty: Intermediate
---

## Statement

A model such as CLIP turns pictures and texts into vectors of the same space, so that a photo of a cat is close to the words "a cat". Then one search could go through both. In practice, it returns nothing but texts. All texts lie in one region of the space and all pictures in another, and a question is a text. This is the *modality gap*. A small correction closes it.

There are $n$ vectors of length $d$, and `kinds` is a list of $n$ texts, such as `"text"` and `"picture"`. Write three functions:

- `cosine_search(question, vectors, k)` returns the indices of the `k` vectors, $(n, d)$, with the largest cosine to the question, $(d,)$, the best one first. With equal cosines, the smaller index comes first.
- `center_by_kind(vectors, kinds)` subtracts from each vector the mean of all vectors of its kind. It returns the pair of the new vectors, $(n, d)$, and a dictionary from each kind to its mean, $(d,)$.
- `retrieve_across_modalities(question, vectors, kinds, k, question_kind="text")` centers the vectors, subtracts the mean of `question_kind` from the question, and returns what `cosine_search` finds then.

### Example

Four subjects, each as a text and as a picture. The question is a text about a cat.

```python
rng = np.random.default_rng(1)
subjects = rng.normal(size=(4, 32))
noisy = lambda x: x + 0.5 * rng.normal(size=x.shape)
text_side, picture_side = 1.5 * rng.normal(size=(2, 32))
vectors = np.vstack([noisy(subjects) + text_side, noisy(subjects) + picture_side])
kinds = ["text"] * 4 + ["picture"] * 4
words = 2 * ["cat", "bridge", "soup", "violin"]
names = [f"{kind}: {word}" for kind, word in zip(kinds, words)]
question = noisy(subjects[0]) + text_side
for found in (cosine_search(question, vectors, 4),
              retrieve_across_modalities(question, vectors, kinds, 4)):
    print(", ".join(names[i] for i in found))
```

```text output
text: cat, text: bridge, text: soup, text: violin
text: cat, picture: cat, text: soup, picture: bridge
```

### Rules

- The indices are whole numbers in an array, $(k,)$, and `k` is at most $n$.
- No vector has the length 0, neither before nor after the mean is subtracted.
- The kinds stand in any order, and there can be more than two. At least one vector has the kind of the question.
- Nothing that is passed in gets changed.

### Hints

<details>
<summary>Hint 1: the vectors of one kind</summary>

`np.array(kinds) == kind` is a mask for the rows.

</details>

<details>
<summary>Hint 2: sorted downwards, with ties in order</summary>

`np.argsort(-cosine, kind="stable")` keeps the order of equal values.

</details>

## Theory

### Why every text wins

Think of a vector as a sum: what it is about, $c$, and where its kind lies, $g$. For the question, a text about subject $q$, compare a text $i$ and a picture $j$ by the dot product:

$$(c_q + g_t) \cdot (c_i + g_t) = c_q \cdot c_i + g_t \cdot (c_q + c_i) + \|g_t\|^2$$

$$(c_q + g_t) \cdot (c_j + g_p) = c_q \cdot c_j + c_q \cdot g_p + g_t \cdot c_j + g_t \cdot g_p$$

If the parts $g$ are long, the last terms decide. $\|g_t\|^2$ is large, and $g_t \cdot g_p$ is small if the two regions are far apart. So a text gets a bonus that has nothing to do with its subject.

The mean of all texts is $g_t$ plus the mean of their subjects, and for the pictures it is the same with $g_p$. If both kinds deal with the same subjects, then subtracting the means takes away $g_t$ and $g_p$ and shifts all subjects by the same amount. What is left is what the search was meant to compare.

## Explanation

Without the correction, the picture of the cat comes after texts about a bridge and soup. Nothing breaks and nobody sees an error, only that pictures are never found. So count, for real questions, how many results of each kind come up.

The correction needs its condition. If the pictures show products and the texts are contracts, the means differ because the subjects do, and subtracting them removes something real. With very few vectors of a kind, the mean is mostly chance.

There are other ways. One can search each kind alone and [merge the lists by their ranks](agentic-reciprocal-rank-fusion). That needs no means, but the best picture always gets a high place, even if none fits. Or one describes each picture with a sentence and searches only texts. This is robust and loses what the sentence does not say.

A fourth way is *routing*: look at the question first, and search only pictures if it contains words such as "photo" or "diagram", and only tables for "how many". Such rules are quick to write and to understand. But "What does the bridge look like?" has none of the words and still asks for a picture. A rule that decides too early hides the answer completely, so routing should at most move a kind up in the list.

## Afterwards

<details>
<summary>How does the modality gap show itself in a search with text questions?</summary>

Pictures are hardly ever found, since each text has a higher cosine than each picture, whatever they are about. There is no error message.

</details>

<details>
<summary>When does it do harm to subtract the mean of each kind?</summary>

If the kinds deal with different subjects, the means contain real content. With few vectors, the mean is mostly chance.

</details>

<details>
<summary>Why not always send a question with the word "photo" to the pictures only?</summary>

The rule can be wrong, and then the right answer in another kind can no longer be found. Many questions that need a picture do not contain such a word either.

</details>
