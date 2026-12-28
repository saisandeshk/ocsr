---
name: research-ptr-pointer-sequence
title: An answer that points at its own input (pointer networks)
tags: [attention, sequence-models]
difficulty: Advanced
---

## Statement

"Put these seven numbers in order." "In which order should the parcels be delivered?" The answer is made of pieces of the question. A network with a fixed list of possible outputs cannot say it: for seven numbers it would need seven outputs, for eight numbers eight. A *pointer network* has no such list. It uses its [attention](lm-additive-attention) for something else. Attention gives each input a weight, and normally one computes a mean with these weights. Here the weights *are* the answer: the network points at an input.

The inputs are the rows of $E$, $(n, d)$, for any $n$. The state $q$, $(d,)$, says where the network is. It scores input $j$ with

$$s_j = v \cdot \tanh(E_j W_e + q\, W_q)$$

with $W_e$ and $W_q$ of the shape $(d, a)$ and $v$ of the shape $(a,)$. What was pointed at before must not come again. A softmax over the scores of all others gives the probabilities.

- `point(q, E, weights, used)` returns the probabilities, $(n,)$. `weights` is the tuple `(W_e, W_q, v)`, and `used` an array of $n$ truth values: `True` for what is out. There the probability is 0.
- `pointer_sequence(q, E, weights)` points $n$ times. Each time it takes the input with the highest probability, and this input becomes the next state: $q = E_j$. Return the list of the $n$ positions, as `int`.
- `sequence_loss(q, E, weights, order)` measures how likely a given order is: $-\sum_t \ln p_t$, where $p_t$ is the probability of `order[t]`, after the right ones before it. This is what one trains with. Return a `float`.

### Example

Six weights, set by hand, and the network sorts. The first unit compares each number with the last one, the second prefers small numbers. The same weights work for four numbers and for nine.

```python
weights = np.array([[50.0, 1.0]]), np.array([[-50.0, 0.0]]), np.array([10.0, -20.0])
start = np.array([-1.0])
for n in (4, 9):
    x = np.random.default_rng(n).permutation(10)[:n] / 10
    order = pointer_sequence(start, x[:, None], weights)
    print(x[order])
x = np.array([[0.7], [0.2], [0.5]])
print(point(start, x, weights, np.array([False, True, False])).round(3))
for order in ([1, 2, 0], [0, 2, 1]):
    print(order, round(sequence_loss(start, x, weights, order), 2))
```

```text output
[0.  0.1 0.2 0.7]
[0.  0.2 0.3 0.4 0.5 0.6 0.7 0.8 0.9]
[0.055 0.    0.945]
[1, 2, 0] 0.06
[0, 2, 1] 13.44
```

### Rules

- At least one input is not yet used when `point` is called.
- Of equal probabilities, the smaller position is taken.
- `sequence_loss` uses the given order for the states and for what is out, not the network's own choice. The order may name fewer than $n$ positions, and none twice.
- Scores may be in the hundreds. Nothing overflows, and the loss of a very unlikely order is finite.
- `E`, `q` and `used` are not changed.

### Hints

<details>
<summary>Hint 1: how to leave something out</summary>

Give it the score $-\infty$ before the softmax. Setting its probability to 0 afterwards would leave a sum below 1.

</details>

<details>
<summary>Hint 2: a loss that stays finite</summary>

A probability can round to 0, and its logarithm is then $-\infty$. With the logarithm of the softmax this does not happen: $\ln p_j = s_j - \ln \sum_i e^{s_i}$. Write a function for the logarithms, and take the probabilities from it.

</details>

<details>
<summary>Hint 3: the state moves along</summary>

In both sequence functions, each round has the same three steps: point, mark, and move the state. They differ in who chooses the position.

</details>

## Theory

### Why it fits every length

Count the weights: two matrices of the shape $(d, a)$ and a vector $(a,)$. The number $n$ does not appear. Each input is scored by the same small network, and the softmax goes over as many scores as there are. So a network that has been trained on ten points can be asked about twenty.

### The sorting network, read

With one number per input, unit 1 has the value $\tanh(50\,(x_j - q))$. It is nearly $+1$ for everything larger than the last number and $-1$ for everything smaller. Times 10, it says: only upwards. Unit 2 has the value $\tanh(x_j)$ and the weight $-20$: among those, the smallest one. Together this is "the next larger number", in six weights. Numbers that are closer than about 0.05 are too much for it, since the first unit can hardly tell them from equal ones.

Such a network can be trained with examples of sorted numbers, or with good tours through cities. The paper did this for tours, triangulations and convex hulls.

## Explanation

The mask is part of the model and not only of the use. If it were applied only when a tour is written, the training would punish the network for probabilities at places that can never be chosen.

Greedy pointing is not always right. In a tour, the nearest next city can lead into a corner. One can keep several unfinished tours, as in [beam search](txf-lm-beam-search-decoding).

The idea lives on wherever an answer is to be copied. A model that answers from a text can point at the first and the last word of the passage. A summary can choose at each step between writing a word and copying one, which helps with names that are in no vocabulary. In a transformer nobody builds this in any more: [some heads learn to copy](txf-llmeng-speculative-decoding) by themselves.

## Afterwards

<details>
<summary>What does a pointer network return in place of a word from a vocabulary?</summary>

A probability for each of its inputs. The attention weights are the output.

</details>

<details>
<summary>Why can the same pointer network work with inputs of any number?</summary>

Every input is scored by the same small network, and no weight belongs to a certain position or number of inputs.

</details>

<details>
<summary>How do you keep a network from choosing the same input twice?</summary>

Set the score of what is used to minus infinity before the softmax. The probabilities of the others then add up to 1.

</details>
