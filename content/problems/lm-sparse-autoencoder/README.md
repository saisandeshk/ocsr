---
name: lm-sparse-autoencoder
title: "Sparse autoencoder: many features in few numbers"
tags: [interpretability, sparse-autoencoder, features, llm]
difficulty: Advanced
---

## Statement

One neuron of a language model reacts to many things that have nothing to do with each other: a model knows more concepts than its stream has numbers, so it stores them as directions that overlap. A sparse autoencoder tries to take them apart. It describes an activation $x$ with a long list of features $f$, far more than $x$ has numbers, of which only a few may be active at once. From those few it has to build $x$ again.

$$f = \text{ReLU}\left((x - b_{\text{dec}})\,W_{\text{enc}} + b_{\text{enc}}\right) \qquad \hat{x} = f\,W_{\text{dec}} + b_{\text{dec}}$$

$$L = \frac{1}{N}\sum_{n}\left(\lVert x_n - \hat{x}_n\rVert^2 + \lambda \sum_j |f_{nj}|\right)$$

The second term makes the list sparse, and it can be cheated: features half as large with decoder rows twice as long build the same $\hat{x}$ and cost half as much. So the rows of $W_{\text{dec}}$, one direction for each feature, are kept at length 1.

- `sae_forward(x, W_enc, b_enc, W_dec, b_dec)` takes activations `(N, d)`, the matrices `(d, m)` and `(m, d)`, and the vectors `(m,)` and `(d,)`. It returns `(x_hat, f)`, of shapes `(N, d)` and `(N, m)`.
- `sae_loss(x, x_hat, f, l1_coeff)` returns $L$, with $\lambda$ = `l1_coeff`, as a `float`.
- `unit_decoder(W_enc, b_enc, W_dec)` returns the three arrays for the same autoencoder with rows of length 1 in `W_dec`: every `x_hat` stays as it was.

### Example

Three concepts live in two numbers, as directions with 120 degrees between them. When one of them is present, one feature is active and the copy is exact. With two of them at once, the features get in each other's way, and only half comes back.

```python
angles = np.deg2rad([0, 120, 240])
W_dec = np.stack([np.cos(angles), np.sin(angles)], axis=1)
W_enc, b_enc, b_dec = W_dec.T, np.zeros(3), np.zeros(2)
x = np.stack([W_dec[1], 2 * W_dec[2], W_dec[0] + W_dec[1]])
x_hat, f = sae_forward(x, W_enc, b_enc, W_dec, b_dec)
print(f.round(2))
print(x.round(2))
print(x_hat.round(2))
print(round(sae_loss(x, x_hat, f, l1_coeff=0.1), 3))
```

```text output
[[0.  1.  0. ]
 [0.  0.  2. ]
 [0.5 0.5 0. ]]
[[-0.5   0.87]
 [-1.   -1.73]
 [ 0.5   0.87]]
[[-0.5   0.87]
 [-1.   -1.73]
 [ 0.25  0.43]]
0.217
```

### Rules

- The squared error is summed over the `d` numbers and averaged over the `N` examples. The features are treated the same way.
- No row of `W_dec` is zero.
- What is passed in stays as it was.

### Hints

<details>
<summary>Hint 1: sum or mean</summary>

Each of the two terms of the loss has two axes. Over which one do you sum, and over which one is the mean?

</details>

<details>
<summary>Hint 2: what must not change</summary>

Row `j` of the decoder is divided by its length. By what does feature `j` have to be multiplied, so that their product is the same?

</details>

<details>
<summary>Hint 3: change the feature through the encoder</summary>

$f_j$ comes out of a ReLU, and $\text{ReLU}(c\,z) = c\,\text{ReLU}(z)$ for $c > 0$. Which column and which number do you have to multiply with $c$?

</details>

## Explanation

The error is summed over the numbers of one example, not averaged. With the mean over everything, as `np.mean` would do it, the first term would be `d` times smaller, and the same `l1_coeff` would press far harder on the features.

$b_{\text{dec}}$ is subtracted before the encoder and added again behind the decoder. It learns the center of the activations, and the features only have to describe what differs from it.

`unit_decoder` works because a ReLU lets a positive factor through. What the decoder loses in length, the feature gains, by way of its column in the encoder and its bias. The product stays the same. After it, the size of a feature says how much of its direction is in $x$, and features can be compared. During training, the rows are brought back to length 1 after every step, or the length is multiplied into the penalty: $\lambda \sum_j f_j \lVert W_{\text{dec}, j}\rVert$.

The penalty has a side effect: it makes all features smaller, even those that are needed, so $\hat{x}$ comes out too short. Newer variants avoid it. TopK keeps the `k` largest features and has no penalty. JumpReLU learns a threshold for each feature.

After training, one looks at the texts in which a feature is most active and gives it a name. Often this works well. That these are the concepts with which the model itself computes is an assumption, not a result.

## Afterwards

<details>
<summary>Why does a sparse autoencoder have more features than its input has numbers?</summary>

The model stores more concepts than it has numbers, as directions that overlap. Each one is to get a feature of its own.

</details>

<details>
<summary>What do the two terms of the loss want?</summary>

The squared error wants a true copy of the input. The sum of the features wants few and small ones.

</details>

<details>
<summary>Why must the decoder rows be kept at length 1?</summary>

Else the penalty can be cheated: long rows and tiny features give the same copy at a lower price.

</details>
