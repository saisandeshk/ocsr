---
name: txf-llmeng-mixture-of-experts
title: Ask two of eight
tags: [mixture-of-experts, transformers]
difficulty: Intermediate
---

## Statement

A larger feed-forward layer knows more, and every word pays for all of it. In a *mixture of experts*, there are eight such layers side by side, and a small *router* sends each word to two of them. So the model has eight times as much room for knowledge, and each word costs only twice as much as before.

For $N$ words with $d$ numbers and $E$ experts:

- `route(x, W, k)` gives each word its experts. The scores are $xW$, with `x` $(N, d)$ and `W` $(d, E)$. Take the $k$ experts with the highest scores, the best one first, and apply a softmax over these $k$ scores only. Return the pair `(chosen, weights)`, both $(N, k)$.
- `mixture(x, W, experts, k)` returns for each word the sum of what its experts say, each times its weight, $(N, d)$. `experts` is a list of $E$ functions. Each takes words $(n, d)$ and returns an array of the same shape.

Each expert has to be called *at most once*, with all of its words together, and not at all if it has none. That is what makes it fast: a call with 1,000 words takes hardly longer than one with a single word.

### Example

Three experts that multiply by 1, 10 and 100. The first word goes to the experts 1 and 2 with equal weights, and so on.

```python
experts = [lambda x, c=c: c * x for c in (1.0, 10.0, 100.0)]
x = np.array([[1.0, 0.0], [0.0, 1.0], [1.0, 1.0]])
W = np.array([[0.0, 5.0, 5.0], [np.log(3), 0.0, -9.0]])
chosen, weights = route(x, W, k=2)
print(chosen.tolist(), weights.round(3).tolist())
print(mixture(x, W, experts, k=2).round(2))
```

```text output
[[1, 2], [0, 1], [1, 0]] [[0.5, 0.5], [0.75, 0.25], [0.98, 0.02]]
[[55.    0.  ]
 [ 0.    3.25]
 [ 9.82  9.82]]
```

### Rules

- $1 \le k \le E$. If two experts have the same score, the one with the smaller number comes first.
- Scores can be 1,000 apart without an overflow.
- Within one call, an expert gets its words in the order in which they stand in `x`.
- `x` and `W` are not changed.

### Hints

<details>
<summary>Hint 1: the best k, in order</summary>

A stable sort of the *negative* scores puts the highest first, and keeps the smaller number in front if two are equal. `np.take_along_axis` picks the scores that belong to the chosen numbers.

</details>

<details>
<summary>Hint 2: from the view of an expert</summary>

Do not go through the words. Go through the experts, and ask for each one: in which rows and in which of the $k$ places of `chosen` does my number stand? `np.nonzero(chosen == e)` answers both.

</details>

<details>
<summary>Hint 3: putting it back</summary>

A word gets something from several experts. With the rows of an expert, `out[rows] += ...` adds to them. An expert is never chosen twice by the same word, so no row occurs twice.

</details>

## Theory

### Knowledge and work are two things

In an ordinary model, every weight takes part in every word. Here, a word uses the router, two experts, and nothing of the other six. So the number of weights says how much the model can store, and the number of *active* weights what a word costs. Mixtral has 47 billion weights and uses 13 billion for each word. DeepSeek-V3 has 671 billion and uses 37.

All weights still have to be in memory. For one person, that is a bad deal. For a service with thousands of people, there are enough words for every expert at any time.

### Why the softmax is over the chosen ones

The weights of the chosen experts have to add up to 1, or the output would get smaller whenever the router is unsure. And no gradient reaches the experts that were not chosen. So an expert that is never asked does not learn, and will not be asked later either. Keeping them [all busy](research-switch-load-balancing) is a problem of its own.

## Explanation

The loop runs over $E$ experts and not over $N$ words. For each, the words are collected, computed together and put back. In programs for many cards, the experts live on different ones, and this collecting becomes sending words from card to card.

The choice itself has no gradient: a slightly different score mostly leads to the same two experts. The router learns through the *weights*. If the first expert helped more than the second, its weight goes up.

Nobody decides what an expert is for. One finds later that some like punctuation, others verbs or numbers. The word "expert" promises more than that.

## Afterwards

<details>
<summary>What is the difference between the weights and the active weights of a mixture of experts?</summary>

All weights store knowledge and have to be in memory. Only the router and the chosen experts take part in a word, and they decide what it costs.

</details>

<details>
<summary>How does the router learn, although choosing the best k has no gradient?</summary>

Through the weights of the chosen experts. An expert that helps gets a higher score, and so is chosen more often.

</details>
