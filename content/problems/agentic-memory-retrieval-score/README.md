---
name: agentic-memory-retrieval-score
title: "What should an agent remember now?"
tags: [agents, memory, retrieval]
difficulty: Intermediate
---

## Statement

An agent that runs for weeks has more memories than fit into a prompt. For each question it has to choose a few. In the work on Generative Agents, a town of simulated people, every memory got a score from three signals: how fresh it is, how important it was, and how well it fits the question.

$$\text{score} = w_r\,\gamma^{\,t - t_{\text{last}}} + w_i\,\frac{I}{10} + w_s\,\cos(q, e)$$

$t$ is the present time in hours, $t_{\text{last}}$ the time when the memory was last used, $\gamma$ a number a little below 1, and $I$ an importance from 1 to 10. $q$ and $e$ are the embeddings of the question and of the memory. A memory is a dict with the keys `embedding`, `importance` and `last_access`.

- `cosine(a, b)` returns the cosine of two lists of numbers, a `float`.
- `memory_scores(memories, query, now, decay, weights)` returns the list of the scores. `decay` is $\gamma$, and `weights` is $(w_r, w_i, w_s)$.
- `top_memories(memories, query, now, k, decay, weights)` returns the indices of the `k` best, the best one first. With equal scores, the lower index comes first.
- `recall(memories, query, now, k, decay, weights)` returns the same, and marks the chosen memories as used: their `last_access` becomes `now`.

### Example

What shall I cook? The allergy was noted 200 hours ago. It is important and fits, and wins against a fresh memory. An hour after it was used, its score is much higher: what is used stays fresh.

```python
memories = [
    {"embedding": [0.0, 1.0], "importance": 1, "last_access": 199.0},
    {"embedding": [0.8, 0.6], "importance": 9, "last_access": 0.0},
]
args = 0.99, (1.0, 1.0, 1.0)
question = [1.0, 0.0]
print(np.round(memory_scores(memories, question, 200, *args), 2))
print(recall(memories, question, 200, 1, *args))
print(np.round(memory_scores(memories, question, 201, *args), 2))
```

```text output
[1.09 1.83]
[1]
[1.08 2.69]
```

### Rules

- The cosine with a vector of zeros is 0.
- If there are fewer than `k` memories, all of them are returned.
- Only `recall` changes anything, and only `last_access` of the memories that it returns.

### Hints

<details>
<summary>Hint 1: three signals, one scale</summary>

Each of the three terms has a largest value. What is it, and why is the importance divided by 10?

</details>

<details>
<summary>Hint 2: sort indices, not scores</summary>

You want the places of the best scores. What do you have to sort, and by which key? Python's sort keeps the order of equal elements.

</details>

<details>
<summary>Hint 3: first choose, then mark</summary>

If a memory is marked as used while others are still being scored, what changes? `recall` can leave the whole choice to a function that you have.

</details>

## Explanation

All three signals end at 1, so that the weights mean something. With raw importance from 1 to 10, the other two would hardly count.

The decay is a half-life in another form. With 0.99 per hour, a memory loses half of its freshness in 69 hours, since $0.99^{69} \approx 0.5$. It never reaches 0, so an old memory can still win by the other two signals.

`recall` is the part that makes this a memory and not only a search. What is used stays available, and what nobody asks for fades. It is also the only function that changes its argument. The choice is made by `top_memories`, which has no side effects and can be called for a look.

The original work brings each signal to the range from 0 to 1 by its smallest and largest value among all memories, and the importance is rated by the language model at the moment when the memory is stored. For many memories one does not score all of them: a vector index finds a few hundred that fit, and only those get the full score.

## Afterwards

<details>
<summary>Which three signals decide what an agent recalls?</summary>

How recently a memory was used, how important it was rated, and how similar it is to the question.

</details>

<details>
<summary>What does the decay count from, and why?</summary>

From the last use and not from the creation. A memory that is needed again and again stays fresh.

</details>
