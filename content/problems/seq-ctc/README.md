---
name: seq-ctc
title: Learn to write down speech, without knowing when each letter was said (CTC)
tags: [sequence models, dynamic programming, loss]
difficulty: Mastery
---

## Statement

A recording of speech has 100 short frames per second. A network gives for each frame a probability for each letter. You know the text, "cat", but nobody has marked in which frames the "a" is. CTC, *connectionist temporal classification*, trains the network anyway: it adds up the probabilities of all ways to spread the text over the frames.

There is one more symbol, the *blank*, with the number 0. It means "no letter here". A *path* has one symbol per frame. The text of a path is what is left if you first turn each run of equal symbols into one symbol, and then remove the blanks. So `c c - a a t` and `c - a - - t` both say "cat", and a double letter needs a blank in between: `l - l`. The frames are independent, so the probability of a path is the product of the probabilities of its symbols.

`scores` has the shape `(T, C)`: `T` frames and `C` symbols, before the softmax. Texts are tuples of integers from 1 to `C - 1`. Write three functions.

- `collapse(path)` returns the text of a path, as a tuple.
- `ctc_loss(scores, text)` returns $-\ln \sum_{\text{paths of text}} \text{probability}$ and the gradient of this number at `scores`, `(T, C)`.
- `read(scores, width)` returns the most probable *text*, a tuple. Go through the frames and keep the `width` most probable beginnings of texts.

### Example

Two frames, and in both the blank has 60 % and the letter 1 has 40 %. The most probable path is two blanks, which is the empty text. But three paths say `1`, and together they win.

```python
P = np.array([[0.6, 0.4], [0.6, 0.4]])
print(collapse([1, 1, 0, 2, 0, 2, 2]))
for text in ((), (1,), (1, 1)):
    print(text, np.exp(-ctc_loss(np.log(P), text)[0]).round(6))
print(collapse(P.argmax(axis=1)), read(np.log(P), width=4))
print(ctc_loss(np.log(P), (1,))[1].round(4))
```

```text output
(1, 2, 2)
() 0.36
(1,) 0.64
(1, 1) 0.0
() (1,)
[[ 0.225 -0.225]
 [ 0.225 -0.225]]
```

### Rules

- `T` can be 1,000 and `C` 30. There are $30^{1000}$ paths, so go through the frames and not through the paths, and mind that a probability can be smaller than the smallest float.
- `text` can be empty. If it does not fit into the frames, the loss is `inf` and the gradient is 0 everywhere. The loss is a `float`.
- The gradient is the one at `scores`, not at the probabilities.
- `read`: the probability of a beginning is the sum over all paths of the frames so far that say exactly this text. After each frame, only the `width` most probable ones stay. The result is the most probable text after the last frame. No test has two texts that are equally probable at a place where it matters.
- Nothing that is passed in is changed.

### Hints

<details>
<summary>Hint 1: a road for the paths</summary>

Put a blank before, after and between all letters: `- c - a - t -`. A path walks along this road from left to right, one frame per step. It may stay, or go one place on. When may it go two places on? Where may it begin and end?

</details>

<details>
<summary>Hint 2: the gradient without differentiating the recursion</summary>

Let $\gamma_t(s)$ be the probability, given the text, that the path uses symbol $s$ in frame $t$. The gradient at `scores[t]` is $\text{softmax} - \gamma_t$. You get $\gamma$ from the sums over all ways from the beginning to a place of the road, and the sums from this place to the end. The second one is the first one for a road and a recording that run backward.

</details>

<details>
<summary>Hint 3: two numbers for each beginning</summary>

If the text so far is `(1,)` and the next frame says `1`, the text becomes `(1, 1)` or stays `(1,)`. This depends on whether the last frame was a blank. So keep two probabilities for each text: for the paths that end with a blank, and for those that do not.

</details>

## Theory

### The gradient is what was said minus what should be

Let $y_t = \text{softmax}(\text{scores}_t)$, and let $Z$ be the sum over all paths $\pi$ of the text of $\prod_t y_t(\pi_t)$. For one path, the derivative of $\ln y_t(\pi_t)$ with respect to the score of symbol $k$ is $[\pi_t = k] - y_t(k)$. So

$$\frac{\partial}{\partial\, \text{scores}_{tk}} (-\ln Z) = -\frac{1}{Z} \sum_\pi \text{prob}(\pi)\, \big([\pi_t = k] - y_t(k)\big) = y_t(k) - \gamma_t(k)$$

where $\gamma_t(k)$ is the share of the paths, weighted by their probability, that have $k$ in frame $t$. In ordinary classification, the target is a fixed 0 or 1. Here it is the network's own opinion about where the letters are, corrected by the text.

## Explanation

The most probable path and the most probable text are different things, and the example shows it with two frames. Reading the best symbol of each frame is fast and often good. It fails where the network is not sure, and there `read` is better. In practice one also multiplies the probability of a language model at each new letter, which is possible exactly because the beginnings are texts and not paths.

With `width` as large as the number of all texts, `read` is exact. With a small one it can lose the winner early, as [every beam search](txf-lm-beam-search-decoding) can.

Networks trained with CTC make sharp peaks: almost all frames say blank, and each letter has a frame or two. Nothing in the loss asks for this. It comes from the gradient, since the blank fits nearly everywhere in the road.

The assumption that the frames are independent is the weak point. The network cannot say "either `ai` or `y`, but no mixture". Models that write one letter after another do not have this problem, but they do not know where in the recording they are, and they need the whole recording first. Many programs that write along while you speak use a relative of CTC, the *transducer*, which has a little of both.

PyTorch's `ctc_loss` wants the logarithms of the probabilities and not the scores. If you pass scores without a `log_softmax`, it computes a number without a complaint.

## Afterwards

<details>
<summary>What is the blank for in CTC?</summary>

It says that a frame has no letter, and it separates two equal letters. Without it, a run of the same symbol could not be told apart from a double letter.

</details>

<details>
<summary>What does the CTC loss add up?</summary>

The probabilities of all paths, one symbol per frame, that become the given text when runs are merged and blanks are removed.

</details>

<details>
<summary>Why is the text of the most probable path not always the most probable text?</summary>

A text gets the sum of all of its paths. Many paths of middle size can weigh more than the single best one.

</details>
