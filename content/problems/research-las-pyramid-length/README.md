---
name: research-las-pyramid-length
title: Half as many steps in every layer (the pyramid that listens)
tags: [audio, recurrent-networks, attention]
difficulty: Intermediate
---

## Statement

Ten seconds of speech are 1,000 frames, one every hundredth of a second. As text they are perhaps 150 letters. A network that writes this text with [attention](lm-additive-attention) has to find for each letter the few frames that belong to it, among a thousand that all look alike. In 2015, a network that tried this had learned little after a month of training.

What helped was a pyramid. Each layer puts two neighboring steps side by side into one, and then reads the shorter row. After three such layers, 1,000 steps have become 125.

The starter brings [`bidirectional_rnn(xs, lengths, forward, backward)`](seq-rnn-bidirectional) along, which reads a batch from both sides and returns $(T, N, 2H)$, with zeros behind the end of each recording.

- `halve(xs, lengths)` puts each pair of steps side by side. `xs` is $(T, N, D)$, the steps first, and `lengths` is $(N,)$, how many steps of each recording are real. Step 0 of the result has the numbers of step 0 and then those of step 1, step 1 those of 2 and 3, and so on. It returns the pair of the new steps, $(\lceil T / 2 \rceil, N, 2D)$, and the new lengths, $(N,)$.
- `listen(xs, lengths, layers)` is the whole pyramid. `layers` holds a pair `(forward, backward)` of weights for each layer. The first layer reads all steps. Before every further one, the steps are halved. It returns the output of the last layer and its lengths.

### Example

Two short recordings with one number per step. Then ten seconds and three seconds, with 40 numbers per frame, through one layer and a pyramid of three on top of it.

```python
xs = np.array([[1, 10], [2, 20], [3, 30], [4, 0], [5, 0.0]])[:, :, None]
short, lengths = halve(xs, np.array([5, 3]))
print(short[:, 0].tolist(), short[:, 1].tolist(), lengths)

rng = np.random.default_rng(0)
def weights(D, H):
    return tuple(rng.normal(0, 0.1, s) for s in ((H, D), (H, H), (H,), (H,)))
layers = [(weights(D, 8), weights(D, 8)) for D in (40, 32, 32, 32)]
out, lengths = listen(rng.normal(size=(1000, 2, 40)), np.array([1000, 301]), layers)
print(out.shape, lengths)
```

```text output
[[1.0, 2.0], [3.0, 4.0], [5.0, 0.0]] [[10.0, 20.0], [30.0, 0.0], [0.0, 0.0]] [3 2]
(125, 2, 16) [125  38]
```

### Rules

- A recording with an odd number of steps gets zeros beside its last one, and its new length is rounded up.
- Behind the end of a recording there may be anything in `xs`. In the result of `halve`, it must be 0 there, also in the second half of a last pair.
- No loop over the recordings, and none over the steps in `halve`.
- Nothing that is passed in gets changed.

### Hints

<details>
<summary>Hint 1: clean up first</summary>

A mask with the shape $(T, N, 1)$ says which steps are real. If everything else is 0 from the start, the odd case takes care of itself.

</details>

<details>
<summary>Hint 2: every second step</summary>

`xs[0::2]` are the steps 0, 2, 4 and `xs[1::2]` the steps 1, 3, 5. They can be joined along the last axis if both have the same number of steps. When do they not?

</details>

## Theory

### What gets cheaper

For each letter, attention scores every step of the listener. For 150 letters and 1,000 steps, these are 150,000 scores, for 125 steps 19,000. The upper layers read fewer steps as well. With $T$ steps in the first layer, all of them together read

$$T + \frac T2 + \frac T4 + \frac T8 < 2T$$

So three more layers cost less than a second one of full length would.

The larger gain is in the learning. A thousand candidates for each letter, nearly the same from one to the next, give a weak and blurred gradient. With 125, each stands for 80 milliseconds, about as long as a sound of speech lasts.

### Why side by side

One could drop every second step, or take the mean of two. Side by side, nothing gets lost: the next layer sees all numbers of both and decides itself what it keeps. The price is that its input is twice as wide.

## Explanation

The order of the reshaping is where this goes wrong. With the steps on the first axis, `xs.reshape(T // 2, N, 2 * D)` runs without an error and puts two *recordings* side by side instead of two steps. For a batch of one, nobody notices.

The lengths have to be halved along with the steps. If they are forgotten, the next layer takes the filler for speech.

In speech recognition today, one or two convolutions with a stride of 2 do the same at the bottom of the network: the frames come out four times fewer, before the first expensive layer. Networks for pictures shrink their maps in the same way, and some language models that read single bytes do it with letters.

## Afterwards

<details>
<summary>What does a pyramid layer do with the steps of the layer below?</summary>

It puts each two neighbors side by side into one step, so that there are half as many, each twice as wide. Then it reads the shorter row.

</details>

<details>
<summary>1,000 frames go through three pyramid layers. How many steps are left?</summary>

125, an eighth.

</details>

<details>
<summary>Why does this help the attention of the network that writes?</summary>

It has eight times fewer places to choose from, and neighboring ones differ more. That is cheaper, and above all it can be learned.

</details>
