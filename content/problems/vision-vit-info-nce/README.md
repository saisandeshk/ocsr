---
name: vision-vit-info-nce
title: Which caption belongs to which picture?
tags: [contrastive-learning, softmax, embeddings]
difficulty: Advanced
---

## Statement

Nobody has to label pictures any more. The web holds hundreds of millions of them with a caption beside. A network turns each picture into a vector, another one each caption. The task: among all captions of the batch, find the one that belongs to this picture. Whoever can do this has learned what is in pictures.

Let `images` and `texts` both be $(N, D)$, where row $i$ of one belongs to row $i$ of the other. The *score* of a pair is the cosine between the two vectors, divided by a temperature $\tau$:

$$s_{ij} = \frac{a_i \cdot b_j}{\tau\, \lVert a_i \rVert\, \lVert b_j \rVert}$$

Each picture chooses among $N$ captions with a softmax, and the right one is number $i$. The *InfoNCE* loss is the mean cross-entropy of these choices:

$$L = -\frac{1}{N} \sum_{i=1}^{N} \log \frac{e^{s_{ii}}}{\sum_j e^{s_{ij}}}$$

Write `info_nce(images, texts, temperature=0.07)`. Return the pair of the loss, as a `float`, and its derivatives $\partial L / \partial s_{ij}$, $(N, N)$. They tell how each pair is pushed: a positive entry pushes the two apart, a negative one pulls them together.

### Example

Three pictures with their captions. The second caption also fits the first picture fairly well. Of all wrong pairs, this one is pushed apart most strongly by far.

```python
images = np.array([[1.0, 0.0, 0.0], [0.0, 1.0, 0.0], [0.0, 0.0, 1.0]])
texts = np.array([[2.0, 0.0, 0.0], [0.9, 1.0, 0.0], [0.0, 0.1, 1.0]])
loss, push = info_nce(images, texts, temperature=0.2)
print(round(loss, 4))
print(push.round(3))
```

```text output
0.0855
[[-0.055  0.053  0.002]
 [ 0.008 -0.02   0.013]
 [ 0.002  0.002 -0.005]]
```

### Rules

- No vector is all zeros. Its length plays no part.
- Small temperatures such as 0.001 must not overflow. The scores are then up to 1000.
- Only pictures choose here, among captions. The other direction is not part of the loss.
- Nothing that is passed in gets changed.

### Hints

<details>
<summary>Hint 1: all pairs at once</summary>

Give each row the length 1. Which product then holds all $N^2$ cosines?

</details>

<details>
<summary>Hint 2: the loss without overflow</summary>

$\log \sum_j e^{s_{ij}}$ does not change its meaning if you pull the largest score of the row out of the sum.

</details>

<details>
<summary>Hint 3: how a score is pushed</summary>

For one row, the loss is $-s_{ii} + \log \sum_j e^{s_{ij}}$. What is the derivative of the second part by $s_{ij}$? You have computed it already.

</details>

## Theory

### The push is a probability

Differentiate the loss of row $i$ by one of its scores:

$$\frac{\partial}{\partial s_{ij}} \Big( -s_{ii} + \log \sum_k e^{s_{ik}} \Big) = \frac{e^{s_{ij}}}{\sum_k e^{s_{ik}}} - [i = j] = p_{ij} - [i = j]$$

$p_{ij}$ is the probability with which picture $i$ would choose caption $j$. So a wrong caption is pushed away as strongly as it was believed, and the right one is pulled closer by what its probability lacks to 1. In each row, push and pull add up to 0.

### What the loss can tell

Whoever guesses blindly gives $1/N$ to each caption, and pays $\log N$. For any pair of networks,

$$I(\text{picture}; \text{caption}) \ge \log N - L$$

holds on average over the batches, where $I$ is the [mutual information](math-mutual-information): how much a picture tells about its caption. Making $L$ smaller raises what the vectors provably know of each other. But the right side never gets above $\log N$. With a small batch, one cannot learn more than telling apart a few captions.

## Explanation

The temperature decides who gets pushed. With a small $\tau$, only the few captions that come close to the right one matter, the *hard* negatives. With a large one, all are pushed alike. In CLIP, $\tau$ starts at 0.07 and is learned with the rest.

The other captions are free: they are in the batch anyway. That is why these methods want huge batches, often tens of thousands of pairs. Then sometimes two captions fit the same picture, and one of them is pushed away without deserving it.

Real training also lets the captions choose among the pictures, and takes [the mean of both losses](research-clip-symmetric-loss).

Leaving out the lengths would allow the network to lower the loss by making all vectors longer. With cosines, only directions count, and the temperature takes over the role of the length.

## Afterwards

<details>
<summary>What does one row of the InfoNCE loss ask?</summary>

Which of the $N$ candidates in the batch belongs to this one? It is the cross-entropy of a softmax over their similarities.

</details>

<details>
<summary>How strongly is a wrong candidate pushed away?</summary>

In proportion to the probability that the softmax gives it. Those that are most often mistaken for the right one are pushed most.

</details>

<details>
<summary>What does the loss amount to if the vectors know nothing?</summary>

$\log N$, for $N$ candidates.

</details>
