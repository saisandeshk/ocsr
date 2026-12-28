---
name: research-memnet-hop
title: Where is the ball? Look twice (memory networks)
tags: [memory, attention, question-answering]
difficulty: Intermediate
---

## Statement

"Anna took the ball. Ben took the book. Anna went to the garden. Anna went to the kitchen. Where is the ball?" No sentence of the story says so. One has to look twice: first, who has the ball? Then, where did this person go last?

A *memory network* does this with attention. Each sentence $i$ of the story is stored twice, as a *key* that it is found by, and as a *value* that it gives. The network has a state $u$, $(d,)$, which is the question at first. In one *hop* it compares its state with all keys, reads the mean of the values, and adds what it has read to its state:

$$p = \text{softmax}(K u), \qquad u' = u + \sum_i p_i V_i$$

Now it knows more, and the next hop can look for something else. For this, each hop has keys and values of its own.

- `hop(u, keys, values)` returns the pair `(u', p)`. `keys` and `values` are $(n, d)$ for $n$ sentences, and `p` is $(n,)$.
- `run_hops(u, memory)` makes one hop after the other. `memory` is a list with a pair `(keys, values)` for each. It returns the last state, $(d,)$, and all weights, one row for each hop, $(\text{hops}, n)$.

### Example

Each word is an axis of its own, and the keys are set by hand. In the first hop, a sentence is found by its last word and gives its first one: from the ball to Anna. In the second one it is the other way round, and later sentences are a bit louder. The last two numbers of the state stand for the garden and the kitchen.

```python
words = ["ball", "book", "Anna", "Ben", "garden", "kitchen"]
axis = {word: np.eye(6)[i] for i, word in enumerate(words)}
story = [("Anna", "ball"), ("Ben", "book"), ("Anna", "garden"), ("Anna", "kitchen")]
first, last = (np.array([axis[pair[i]] for pair in story]) for i in (0, 1))
later = 8 + 3 * np.arange(4)[:, None]
memory = [(8 * last, first), (later * first, last)]
for hops in (1, 2):
    u, p = run_hops(axis["ball"], memory[:hops])
    print("hop", hops, "looks at", p[-1].round(2), " places:", u[4:].round(2))
```

```text output
hop 1 looks at [1. 0. 0. 0.]  places: [0. 0.]
hop 2 looks at [0.   0.   0.05 0.95]  places: [0.05 0.95]
```

After one hop, the network knows nothing about any place. After two, the ball is in the kitchen.

### Rules

- Scores may be large. The softmax does not overflow.
- The number of sentences may differ from the length $d$.
- With an empty list, the state comes back as it was, and the weights have the shape $(0, 0)$.
- Nothing that is passed in gets changed.

### Hints

<details>
<summary>Hint 1: one hop is one line of attention</summary>

The state is the query. For each sentence you want one score: which product of `keys`, $(n, d)$, and `u`, $(d,)$, gives $(n,)$?

</details>

<details>
<summary>Hint 2: nothing to stack</summary>

A list of rows becomes a table with `np.array(rows)`. For an empty list, this has the shape `(0,)`. `reshape(len(rows), -1)` cannot guess either. Treat this case by itself.

</details>

## Theory

### Why one look is not enough

After the first hop, the state holds "ball" and "Anna". Only now does the question "where is Anna?" exist. No single comparison with the original question could find the sentence about the kitchen, because the two have no word in common. Each hop follows one link of a chain. A question with three links needs three hops.

### Why the state is added and not replaced

With $u' = o$, the network would forget the question. With $u' = u + o$ it keeps everything and collects. The gradient profits as well: it has a direct way back to the question and to each hop, as in a [residual block](vision-modern-residual-block).

## Explanation

In the paper, the keys and values are learned. Each hop has two tables with a vector for every word, one for the keys and one for the values, and a sentence is the sum of the vectors of its words. Nobody tells the network which sentences it should look at. It only gets the right answer at the end, and the weights show afterwards which way it took.

A set of sentences has no order, and in this story the order decides. So the paper adds a vector for the place of a sentence in the story. The louder keys of the example do the same job.

Read the formulas once more: a state that asks, keys, values, and a sum added to what was there before. A [transformer](txf-block-assemble-full-block) does this for each word at once, and its layers are the hops. That is why depth helps with questions whose answer has to be put together from several places.

## Afterwards

<details>
<summary>What does one hop of a memory network do?</summary>

It compares its state with a key for each stored sentence, reads the mean of the values with these weights, and adds it to its state.

</details>

<details>
<summary>For which questions does one need several hops?</summary>

For those whose answer is a chain: the first look finds what one has to look for in the second.

</details>

<details>
<summary>Why does each sentence have a key and a value, and not a single vector?</summary>

What a sentence is found by is not what one wants to know from it. "Anna took the ball" is found by the ball and gives Anna.

</details>
