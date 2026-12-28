---
name: research-switch-load-balancing
title: Keep all experts busy
tags: [mixture-of-experts, training]
difficulty: Intermediate
---

## Statement

A [router](txf-llmeng-mixture-of-experts) that is left alone has favorites. An expert that gets a few more words at the start learns faster, looks better to the router, and gets even more. In the end, two of eight experts do all the work, and the others have learned nothing. So one has to keep the load even.

The first way is another term in the loss. For $N$ words and $E$ experts, let $P$ be the probabilities of the router, $(N, E)$, let $f_e$ be the share of the words that go to expert $e$, and $\bar P_e$ the mean of its probabilities over all words:

$$L_{\text{balance}} = E \sum_{e} f_e\, \bar P_e$$

It is 1 if everything is even, and up to $E$ if one expert gets it all.

The newer way does not touch the loss. It gives every expert a *bias*, a number that is added to its score for the choice. After each batch, the bias of an expert that got more than an even share goes down by a small step, and that of one that got less goes up. The router remains free to say what it thinks, and the load gets even all the same.

- `balance_loss(probs, chosen)` returns the loss for the probabilities $(N, E)$ and the expert of each word, $(N,)$, as a `float`.
- `adjust(bias, load, step)` returns the new bias, $(E,)$. `load` says how many words each expert got, $(E,)$. An expert with exactly the mean load keeps its bias.
- `even_out(scores, step, rounds)` starts with a bias of 0 for all. In each round, every word goes to the expert with the highest score plus bias, the first one if several are equal, and then the bias is adjusted. Return the bias after all rounds, and the shares of the experts in each round, $(\text{rounds}, E)$.

### Example

A router that likes expert 0 much too well, with 4,000 words. The loads in the first round, and in the last one.

```python
rng = np.random.default_rng(0)
scores = rng.normal(size=(4000, 4)) + np.array([2.0, 0.5, 0.0, -1.0])
bias, shares = even_out(scores, step=0.02, rounds=200)
print(shares[0].round(2), shares[-1].round(2))
print(bias.round(2))
```

```text output
[0.81 0.13 0.05 0.01] [0.25 0.25 0.25 0.25]
[-1.52  0.02  0.5   1.52]
```

### Rules

- `probs` has rows that add up to 1. An expert may have no words at all.
- Whether a load is above the mean is compared exactly: the load times $E$ against the sum of all loads.
- Nothing that is passed in is changed.

### Hints

<details>
<summary>Hint 1: counting with zeros</summary>

`np.bincount(chosen, minlength=E)` counts the words of each expert, also of those with none.

</details>

<details>
<summary>Hint 2: only the direction counts</summary>

The step is the same however far off an expert is. `np.sign` returns $-1$, 0 or 1. Of which difference, and with which sign?

</details>

## Theory

### What the loss does

Words cannot be moved by a gradient, since $f_e$ is a count. The gradient comes from $\bar P_e$: it lowers the probabilities of an expert in proportion to how many words it has. So the crowded ones lose the most. But this pull is added to that of the real loss. If it is too strong, the router sends words to experts that do not suit them, only to please the balance.

### What the bias does

The bias takes part in the *choice* only. The [weights](txf-llmeng-mixture-of-experts) of the chosen experts are computed from the scores without it. So it changes who works, and not what the router believes. Nothing has to be weighed against the loss. DeepSeek-V3 was trained like this, with a step of 0.001 after each batch.

It is the way in which a heating keeps the temperature: no knowledge of the house, only "too warm" and "too cold", and a small step each time. The loads do not settle exactly. They swing around the even share, by as much as one step moves.

## Explanation

In the example, the biases end up close to the differences that were built into the scores, with the opposite sign. The method has measured how much too well the router likes each expert.

A fixed step has a simple problem: large ones are fast and swing widely, small ones are calm and slow. With a step that shrinks, one gets both.

An even load is not a goal in itself. It keeps all cards of a computer equally busy, since the slowest one decides when the next layer can begin. And it makes sure that every expert gets enough words to learn from.

## Afterwards

<details>
<summary>Why do the experts of a mixture not get an even load by themselves?</summary>

An expert with more words learns faster and gets higher scores, so it is chosen even more often. A small lead grows.

</details>

<details>
<summary>What is the advantage of a bias over an extra term in the loss for balancing the load?</summary>

It changes only which experts are chosen. The router's scores and the loss stay about the task, so the two goals do not pull against each other.

</details>
