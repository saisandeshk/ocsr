---
name: dl-training-representation-learning
title: What ten tasks teach an eleventh (representation learning)
tags: [deep-learning, theory, transfer-learning]
difficulty: Advanced
---

## Statement

A child who knows many animals learns a new one from a single picture. A network can do the same. Its first layers have learned from many tasks what is worth looking at, and for the next task only a little is left to learn. What the tasks share is a *representation*: a few useful numbers in place of many raw ones.

Here is the smallest case in which this can be seen, and computed without any training loop. The input $x$ has $D$ numbers. There are $T$ tasks, and task $t$ has the answer $x \cdot w_t$. The tasks are related: all their $w_t$ lie in the same small space with $k$ directions, the columns of a matrix $U$ of the shape $(D, k)$. Nobody knows $U$.

- `shared_directions(X, Y, k)` finds it from the old tasks. `X` is $(N, D)$, with $N > D$, and `Y` is $(N, T)$, one column for each task. Solve each task by least squares, which gives a matrix of weights $\hat W$, $(D, T)$. Return the $k$ directions that explain most of $\hat W$: its first $k$ left singular vectors, $(D, k)$. $k$ is at most $T$ and at most $D$.
- `few_shot(x, y, U=None)` learns a new task from a handful of examples, `x` of the shape $(n, D)$ and `y`, $(n,)$. It returns the weights, $(D,)$. With a `U`, the weights are $U a$, and only the $k$ numbers $a$ are fitted, by least squares. Without it, all $D$ numbers are fitted by least squares, and `np.linalg.lstsq` chooses the shortest solution.

### Example

50 inputs, and tasks that share 3 directions. The new task has 8 examples, far fewer than inputs. How far are the learned weights from the true ones, as a share of their length? The numbers are medians over 50 such worlds.

```python
def far(w, true):
    return np.linalg.norm(w - true) / np.linalg.norm(true)

for tasks in (3, 5, 10, 50):
    alone, helped = [], []
    for world in range(50):
        rng = np.random.default_rng(world)
        shared = np.linalg.qr(rng.normal(size=(50, 3)))[0]
        X, x = rng.normal(size=(100, 50)), rng.normal(size=(8, 50))
        W, true = shared @ rng.normal(size=(3, tasks)), shared @ rng.normal(size=3)
        U = shared_directions(X, X @ W + 0.1 * rng.normal(size=(100, tasks)), 3)
        y = x @ true + 0.1 * rng.normal(size=8)
        alone.append(far(few_shot(x, y), true))
        helped.append(far(few_shot(x, y, U), true))
    a, h = np.median(alone), np.median(helped)
    print(f"{tasks:2} old tasks: alone {a:.0%}, with their help {h:.0%}")
```

```text output
 3 old tasks: alone 91%, with their help 21%
 5 old tasks: alone 93%, with their help 10%
10 old tasks: alone 93%, with their help 7%
50 old tasks: alone 91%, with their help 5%
```

### Rules

- The columns of the returned directions have the length 1 and are perpendicular to each other. Their signs do not matter.
- `few_shot` works for any number of examples, also for fewer than $k$.
- Nothing that is passed in gets changed.

### Hints

<details>
<summary>Hint 1: all tasks at once</summary>

`np.linalg.lstsq` takes a matrix on the right-hand side and solves for each of its columns.

</details>

<details>
<summary>Hint 2: which directions?</summary>

In the [singular value decomposition](math-svd) $\hat W = A\, S\, B^\top$, the columns of one factor live in the space of the inputs, those of the other in the space of the tasks. Which one has $D$ numbers in each column?

</details>

<details>
<summary>Hint 3: fewer unknowns</summary>

With $w = U a$, the predictions are $x\, U\, a$. So $x U$ is the new input, with $k$ columns.

</details>

## Theory

### Counting unknowns

Alone, the new task has 50 unknown numbers and 8 examples. Infinitely many weights fit all examples, and nothing says which are right. The shortest solution knows nothing of the other 42 directions, and is nearly as wrong as an answer of 0.

With $U$, three numbers are unknown. Eight examples are more than enough.

The knowledge has moved. That only three directions matter, and which ones, was paid for by the old tasks: they had 100 examples each. This is why a network that has read the whole internet can learn a new task from five examples.

### Why several tasks are needed

Each old task shows one direction, its own $w_t$, with some noise. Three tasks span the three directions if they are different enough, and then only as well as the noise allows. With 50 tasks the noise averages out, and $U$ gets sharp. More *examples* of a single task would not help: one task never shows more than its own direction.

## Explanation

In a network, $U^\top x$ is the first layer and $a$ the last one. If one trains the product $x\, U A$ on all tasks at once by gradient descent, with $k$ units in the middle, it ends up in the same space. Here, the singular value decomposition gives the answer in one step because there is no bend in between. With one, the features can be curved, and the reasoning stays the same.

The practice is called *linear probing* or *head only fine-tuning*: freeze the features, fit the last layer. See [run the frozen part only once](vision-freeze-by-depth). If the new task needs something that no old one needed, it lies outside of $U$, and no number of examples can find it. Then the features have to be trained as well.

The number of numbers shows what sharing is worth. A table with an answer for every combination of 50 yes-or-no inputs has $2^{50}$ entries. Features describe each input by a few properties, and every example teaches something about all inputs that share one.

## Afterwards

<details>
<summary>What is a learned representation, and what does it bring for a new task?</summary>

A few numbers, computed from the raw input, that were useful for earlier tasks. The new task has to learn only how to combine them, and needs few examples for that.

</details>

<details>
<summary>Why does one old task with very many examples not give a good representation?</summary>

It shows only the direction that it needs itself. Several different tasks are needed to see everything that they share.

</details>

<details>
<summary>When does a frozen representation fail for a new task?</summary>

When the task depends on something that none of the old ones needed. It is not in the features, and the last layer cannot bring it back.

</details>
