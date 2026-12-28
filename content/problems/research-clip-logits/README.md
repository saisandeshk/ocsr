---
name: research-clip-logits
title: A classifier made of sentences
tags: [vision, multimodal, classification]
difficulty: Intermediate
---

## Statement

A classifier for birds needs thousands of labeled photos of birds, and it can say nothing about flowers. A model that has learned [which caption belongs to which picture](vision-vit-info-nce) needs neither. One writes the classes as sentences, "a photo of a robin", "a photo of a wren", and asks which of them fits the picture best. New classes cost a new sentence. This is *zero-shot classification*.

A single sentence is a matter of luck: "a photo of a crane" may be about the machine. So one writes several for each class, "a crane, a kind of bird", "a crane standing in water", and takes their common direction.

The model has turned all pictures and sentences into vectors with $D$ numbers. Only their direction counts, not their length.

- `class_vectors(prompts)` gets a list of $K$ arrays, one for each class, with the vectors of its sentences, $(M_k, D)$. Bring every sentence to length 1, take the mean for each class, and bring this mean to length 1 again. Return $(K, D)$.
- `classify(images, classes, scale=100.0)` gets vectors of pictures $(N, D)$ and of classes $(K, D)$. The score of a pair is the cosine of the angle between them, times `scale`. Return the softmax of the scores over the classes, $(N, K)$.

### Example

Five classes, and a model whose vectors for sentences scatter widely around the right direction. With one sentence for each class, it gets four of ten pictures right. With more of them, it gets nearly as far as the true directions would.

```python
rng = np.random.default_rng(1)
truth = rng.normal(size=(5, 64))
labels = rng.integers(0, 5, size=1000)
images = truth[labels] + rng.normal(0, 3.0, size=(1000, 64))
for M in (1, 4, 16, 64):
    prompts = [direction + rng.normal(0, 2.5, size=(M, 64)) for direction in truth]
    found = classify(images, class_vectors(prompts)).argmax(axis=1)
    print(f"{M:2} sentences: {(found == labels).mean():.0%}")
found = classify(images, truth).argmax(axis=1)
print(f"the truth:    {(found == labels).mean():.0%}")
```

```text output
 1 sentences: 38%
 4 sentences: 66%
16 sentences: 80%
64 sentences: 85%
the truth:    88%
```

### Rules

- No vector is all zeros, and neither is any mean. The lengths of the vectors in `images` and `classes` can be anything.
- Classes can have different numbers of sentences.
- `scale` can be 1,000 without an overflow.
- Nothing that is passed in is changed.

### Hints

<details>
<summary>Hint 1: a cosine without an angle</summary>

If both vectors have length 1, the cosine is their dot product. All pairs of $N$ pictures and $K$ classes are one matrix product.

</details>

<details>
<summary>Hint 2: along which axis</summary>

`np.linalg.norm(x, axis=1, keepdims=True)` gives one length for each row. Without `keepdims`, the division would run along the wrong axis or fail.

</details>

## Theory

### Why the mean of several sentences

Each sentence points in the direction of its class, plus something of its own: its wording, a second meaning. The mean keeps what all have in common, while the rest partly cancels. With $M$ sentences, the scatter shrinks like $\frac{1}{\sqrt M}$, as for any mean. The first few help most.

The sentences are brought to length 1 first, so that none of them counts more than the others because of the length of its vector, which says nothing about its meaning.

The mean is computed only once. A classifier with 80 sentences for each class costs exactly as much as one with a single sentence.

### What the scale does

Cosines of such models lie close together, for example at 0.31 for the right class and 0.24 for a wrong one. A softmax of these would be nearly even. With a scale of 100, they become 31 and 24, and the right class gets nearly everything. The scale is $\frac1\tau$, one over the temperature in training, where it is [learned](vision-vit-info-nce).

It changes how certain the answers sound, and not which one is the first.

## Explanation

The rows of `class_vectors` play the part of the weights in the last layer of an ordinary classifier. There they are learned from labeled pictures, here a text model writes them.

Such a classifier can only tell apart what the captions in the training spoke about. Counting, or left and right, hardly ever stands in a caption, and there it does little better than chance. How one writes the sentences matters a lot too: with "a photo of a …" instead of the bare word, the accuracy on ImageNet went up by 1.3 points, and with 80 sentences by another 3.5.

If a few labeled pictures are at hand, one can add the mean vector of the pictures of a class to that of its sentences. That often helps more than another hundred sentences.

## Afterwards

<details>
<summary>How can a model classify pictures into classes that it was never trained for?</summary>

The classes are written as sentences and turned into vectors. The class whose vector has the smallest angle to that of the picture is the answer.

</details>

<details>
<summary>Why does one take several sentences for each class?</summary>

Each has something of its own in its vector, such as a second meaning. In the mean, this partly cancels, and the common direction stays.

</details>
