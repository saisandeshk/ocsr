---
name: lm-warmup-stable-decay-schedule
title: Stay fast, and land when you want to
tags: [training, schedules]
difficulty: Beginner
---

## Statement

A [cosine schedule](dl-training-lr-warmup-cosine-decay) has to know from the start how long the training will be. If you want to go on after its end, the learning rate is almost 0, and you have to start again. Another schedule leaves this open: go up to full speed, *stay* there as long as you like, and land in a short straight line whenever you decide to stop. From any point of the flat part one can land, and also go on. It is called WSD, for warmup, stable, decay.

Write `wsd(steps, peak, warmup, low, landing=None, decay=0)`, which returns the learning rate for the steps $0$ to $\text{steps} - 1$ as a float array:

- *Up:* for $t < \text{warmup}$, $\text{peak} \cdot \frac{t + 1}{\text{warmup}}$.
- *Flat:* `peak`.
- *Down:* from step `landing` on, in a straight line: at $t = \text{landing} + k$ it is $\text{peak} + \frac{k + 1}{\text{decay}} (\text{low} - \text{peak})$, for $k = 0, \ldots, \text{decay} - 1$. After that, it stays at `low`.

With `landing=None`, nobody has decided yet, and the flat part goes on to the end.

### Example

The same training, once still flying, and once landing at step 6.

```python
print(wsd(12, peak=1.0, warmup=4, low=0.1).round(2))
print(wsd(12, peak=1.0, warmup=4, low=0.1, landing=6, decay=3).round(2))
```

```text output
[0.25 0.5  0.75 1.   1.   1.   1.   1.   1.   1.   1.   1.  ]
[0.25 0.5  0.75 1.   1.   1.   0.7  0.4  0.1  0.1  0.1  0.1 ]
```

### Rules

- The landing never begins during the warmup: a `landing` below `warmup` is a `ValueError`. So is a landing with `decay` below 1.
- `warmup` can be 0. Then the first step has the full rate.
- The first `landing` steps are exactly the same, with or without a landing.

### Hints

<details>
<summary>Hint 1: three pieces, one after the other</summary>

Begin with an array that holds `peak` everywhere, and write the two ramps over it.

</details>

<details>
<summary>Hint 2: the last step of a ramp</summary>

The up ramp ends with exactly `peak`, and the down ramp with exactly `low`. Which $k$ gives that, if the first one is 0?

</details>

## Theory

### Why land at all?

At full speed, the weights do not settle. They jump around in a valley, and the loss hovers a bit above its bottom, because each step is too large for the last details. As soon as the rate falls, the jumps get smaller and the loss drops sharply, within a few percent of the training. So a model that is stopped in the flat part looks worse than it is.

### What one gains by not deciding early

- *Longer training.* When there is more data next month, go on from the last checkpoint before the landing.
- *Honest comparisons.* From one long run, land at 10 %, 20 %, 50 % of the way. Each landing costs a little and gives a finished model of that size of training. With cosine schedules, each length needs a run of its own from the start.

## Explanation

The formula counts from $k + 1$, so the first step of the landing is already slower and its last one has the rate `low`. The same on the way up: with $\frac{t}{\text{warmup}}$, the very first step would have the rate 0 and be wasted.

A landing takes about 10 % of the steps, and `low` is often 0 or a tenth of the peak. Whether one lands in a straight line or along a curve matters little.

MiniCPM made this schedule known. The best models that come from it are the ones after the landing, but the checkpoint to keep for later is the one before.

## Afterwards

<details>
<summary>What can one do with a flat schedule that a cosine does not allow?</summary>

Decide later how long to train. From any point of the flat part one can land and get a finished model, or go on.

</details>

<details>
<summary>Why does the loss drop when the learning rate falls at the end?</summary>

With large steps, the weights jump around the bottom of the valley. With small ones, they settle.

</details>
