---
name: rl-alignment-reward-hacking-goodharts-law
title: The score rises, the answers get worse
tags: [alignment, rewards, evaluation]
difficulty: Intermediate
---

## Statement

A reward model stands in for the judgment of people. It is mostly right. But somewhere it is wrong: it likes long answers, or flattery, or a certain phrase. As long as one follows its score a little, the answers get better. If one follows it hard, one finds exactly the places where it is wrong. "When a measure becomes a target, it ceases to be a good measure" is known as *Goodhart's law*.

[Best of N](rl-alignment-best-of-n-sampling) is a way to follow a score, and $n$ says how hard. For a pool of answers, each as likely as the next, the scores of the reward model (`proxy`) and the judgment of people (`true`) are known. Both are $(K,)$.

- `shown(proxy, true, n)`: draw $n$ answers and show the one with the highest `proxy`. Return two numbers: the expected `proxy` and the expected `true` of the answer that is shown.
- `where_to_stop(proxy, true, sizes)`: from the list `sizes`, the $n$ with the highest expected `true`. If several are equal, the first one.

`best_of_n(probs, rewards, n)` is there for you. It returns the probability of each answer to be the one shown.

### Example

2,000 answers of varying quality. Two in a hundred flatter the reader: the reward model gives them 3 points more, and people like them 2 points less.

```python
rng = np.random.default_rng(0)
flatters = rng.random(2000) < 0.02
quality = rng.normal(size=2000)
true = quality - 2 * flatters
proxy = quality + rng.normal(0, 0.5, size=2000) + 3 * flatters

for n in (1, 4, 16, 64, 256):
    score, liked = shown(proxy, true, n)
    print(f"best of {n:3}:  score {score:5.2f}  people {liked:5.2f}")
print(where_to_stop(proxy, true, [1, 4, 16, 64, 256]))
```

```text output
best of   1:  score  0.09  people -0.05
best of   4:  score  1.34  people  0.67
best of  16:  score  2.41  people  0.72
best of  64:  score  3.43  people  0.06
best of 256:  score  4.31  people -0.44
16
```

### Rules

- The numbers are exact, not drawn: `shown` gives the same result every time.
- `n` and all entries of `sizes` are at least 1.
- Both results of `shown` are floats.

### Hints

<details>
<summary>Hint 1: a pool is a model</summary>

If every answer of the pool is equally likely, what are the `probs` for `best_of_n`? Which of the two rewards decides what is shown?

</details>

<details>
<summary>Hint 2: an expected value</summary>

With the probability of each answer to be shown, the expected value of anything is a sum of products.

</details>

## Theory

### Why it goes up first and down later

Split the score into what people like, plus an error. A high score can come from a good answer or from a large error. In a pool of ordinary answers, the good ones are more frequent than the large errors, so choosing by the score helps.

The further one goes to the top, the more this turns around. The best of 4 answers is a good one. The best of 256 is the one in which everything comes together, and the errors reach further up than quality does: a flattering answer has 3 points that no honest one can catch up with. In the example, the best of 256 is a flattering one in nine of ten cases.

### It does not depend on best of N

Training with a reward model follows the same curve. There, the [distance](rl-alignment-kl-divergence-distillation-rlhf-penalty) from the first model takes the place of $n$. The score goes on rising during the whole training, and the judgment of people reaches a top and falls. The larger the reward model and the more votes it has seen, the later the top comes.

## Explanation

The danger is that the score alone looks fine at every point of the curve. The turn is only visible in `true`, for which people have to look at answers again. A few hundred judgments, repeated during the training, are enough to find the top.

What delays it: stopping early, the penalty for the distance, several reward models of which one takes the lowest score, and new votes about the answers that the present model gives. The last one is the most thorough, because it corrects the reward model where it is being exploited.

The function is short because the hard part, the probabilities of best of N, is done elsewhere. Only the *choice* is made with `proxy`. The answer that comes out of it can then be measured with anything.

## Afterwards

<details>
<summary>What does Goodhart's law say about a reward model?</summary>

It is a good measure as long as nobody optimizes for it. The harder a model is trained for its score, the more it finds the places where the score is wrong.

</details>

<details>
<summary>The score of the reward model rises steadily. How does one notice that the training has gone too far?</summary>

Only with another measure: people judge answers of the present model from time to time. The score itself rises on.

</details>
