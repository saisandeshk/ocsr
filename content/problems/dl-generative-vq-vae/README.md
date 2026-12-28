---
name: dl-generative-vq-vae
title: A picture out of a small dictionary (VQ-VAE)
tags: [generative-models, autoencoder, quantization]
difficulty: Advanced
---

## Statement

A transformer writes texts word by word. To let it write pictures, a picture has to become a row of words. A *vector-quantized* autoencoder has a dictionary of $K$ vectors, the *codebook*. Its encoder turns each piece of a picture into a vector, and this vector is replaced by the nearest one in the dictionary. What is stored is its number.

- `quantize(z, codebook)` takes the vectors of the encoder, $(N, D)$, and the codebook, $(K, D)$. Return the pair of the numbers of the nearest entries, $(N,)$, and these entries, $(N, D)$. Distances are the usual ones, the root of the sum of squares.

Now the training. "Take the nearest" has no slope, so nothing would come back to the encoder. Three rules help, with $e_n$ as the entry that was chosen for $z_n$:

1. The slope that the decoder sends back to $e_n$ is handed to $z_n$ as if nothing had happened between them.
2. The entry should move to the vectors that chose it: the loss gets $\text{mean}\,(\text{sg}[z] - e)^2$.
3. The vectors should stay near their entries: the loss gets $\beta \cdot \text{mean}\,(z - \text{sg}[e])^2$.

$\text{sg}$ means *stop the gradient*: what stands in it counts as a constant. Both means go over all $N \cdot D$ numbers.

- `gradients(z, codebook, idx, grad_e, beta=0.25)` returns the pair of the slope of the whole loss with respect to `z`, $(N, D)$, and with respect to the codebook, $(K, D)$. `idx` comes from `quantize`, and `grad_e`, $(N, D)$, is what the decoder sends back to the chosen entries.

### Example

Four pieces of a picture and three entries. Entry 2 is chosen by nobody.

```python
codebook = np.array([[0.0, 0.0], [4.0, 4.0], [-9.0, 0.0]])
z = np.array([[1.0, 0.0], [3.0, 5.0], [4.0, 3.0], [1.0, 2.0]])
idx, e = quantize(z, codebook)
print(idx, e.tolist())
grad_z, grad_codebook = gradients(z, codebook, idx, grad_e=np.full((4, 2), 0.1))
print(grad_z)
print(grad_codebook)
```

```text output
[0 1 1 0] [[0.0, 0.0], [4.0, 4.0], [4.0, 4.0], [0.0, 0.0]]
[[0.1625 0.1   ]
 [0.0375 0.1625]
 [0.1    0.0375]
 [0.1625 0.225 ]]
[[-0.5  -0.5 ]
 [ 0.25  0.  ]
 [ 0.    0.  ]]
```

### Rules

- If two entries are equally near, the one with the lower number is chosen.
- The slope of the decoder does not reach the codebook, only the encoder.
- An entry that several vectors have chosen collects the slopes of all of them. One that nobody has chosen gets 0.
- Nothing that is passed in gets changed.

### Hints

<details>
<summary>Hint 1: all distances</summary>

`z[:, None] - codebook` has the shape $(N, K, D)$. Do you need the root to find the nearest?

</details>

<details>
<summary>Hint 2: who gets which part?</summary>

In rule 2, $z$ is a constant. The slope goes to the entry alone, and it points from $z$ to $e$. In rule 3 it is the other way round.

</details>

<details>
<summary>Hint 3: several slopes for one entry</summary>

`grad[idx] += part` counts an entry only once, even if `idx` names it three times. `np.add.at(grad, idx, part)` counts all of them.

</details>

## Theory

### What is saved

A picture of 256 by 256 pixels in three colors has 196,608 bytes. Cut into 32 by 32 pieces, with a dictionary of 8,192 entries, each piece is a number of 13 bits. Together that is 1,664 bytes, 118 times less. The decoder knows how the entries look, as a reader knows the words.

### Why two losses that look the same?

$\text{mean}\,(\text{sg}[z] - e)^2$ and $\text{mean}\,(z - \text{sg}[e])^2$ have the same value. One moves only the entry, the other only the vector. If they were one loss, $\text{mean}\,(z - e)^2$, both would move towards each other at the same speed. The encoder has better things to do: its vectors should say what is in the picture. So its share gets the small factor $\beta$.

Without rule 3, the encoder could run away. Its vectors might grow and grow, and the entries would follow behind them forever.

## Explanation

Rule 1 is called the *straight-through estimator*. It is wrong, strictly speaking: if $z$ moves a little, $e$ usually does not move at all. But it says in which direction $e$ *should* move for a better picture, and sooner or later $z$ crosses the border to another entry. In PyTorch it is one line that everybody has to read twice: `e = z + (e - z).detach()`. The value is $e$, and the slope goes to $z$.

`np.add.at` is the trap in the code. With `grad[idx] += part`, the last vector wins, and the others are forgotten without an error.

Entry 2 gets no slope, so it stays where it is, and nobody will choose it next time either. Such *dead* entries are the main trouble with these models. Often only a small part of a large codebook is in use. Programs count how often each one is chosen, and move the unused ones to the place of a random vector from the encoder.

Many of them do not learn the entries with a loss at all. Each entry becomes the running mean of the vectors that chose it. That is [k-means](unsupervised-kmeans-centroid-update), done batch by batch.

## Afterwards

<details>
<summary>What does a VQ-VAE store for a picture?</summary>

For each piece, the number of the nearest entry in a learned dictionary. The decoder turns the entries back into pixels.

</details>

<details>
<summary>"Take the nearest entry" has no slope. How does the encoder learn all the same?</summary>

The slope that arrives at the chosen entry is handed on to the encoder's vector, as if the two were the same.

</details>

<details>
<summary>What are the two terms with a stopped gradient for?</summary>

One moves the chosen entry towards the vector. The other, with a small factor, keeps the vector near its entry.

</details>
