---
name: ensembles-adaboost
title: Look again at what was wrong (AdaBoost)
tags: [machine-learning, ensembles, boosting]
difficulty: Intermediate
---

## Statement

A tree with a single question is a poor judge, often not much better than a coin. AdaBoost, from 1995, was the first method that made a good judge out of many such poor ones. It gives every row a weight. After each tree, the rows that it got wrong become heavier, and the next tree has to care about them more. In the end all trees vote, and a tree with few mistakes has more to say.

The labels are $-1$ and $1$ here, which makes the formulas short. Write two functions.

`adaboost_train(input, labels, n_rounds, max_depth=1, seed=None)` returns a list of pairs `(tree, alpha)`. All $N$ rows begin with the weight $\frac{1}{N}$. A round does this:

1. Draw $N$ rows with the weights as probabilities, and grow a tree on them.
2. Let the tree predict *all* rows. $\varepsilon$ is the sum of the weights of those that it gets wrong.
3. Its say in the vote is $\alpha = \frac{1}{2} \ln \frac{1 - \varepsilon}{\varepsilon}$.
4. Multiply the weight of each wrong row by $e^{\alpha}$ and that of each right one by $e^{-\alpha}$. Then divide all by their sum.

`adaboost_predict(ensemble, input)` returns $-1$ or $1$ for each row: the sign of $\sum \alpha \cdot \text{prediction}$ over all trees.

The starter brings `build_tree(input, labels, max_depth)` and `predict_tree(tree, input)` along.

### Example

The label is 1 only from 2 to 6. The first tree finds the lower border, the third one the upper. After five rounds, the vote has both.

```python
X = np.arange(9.0)[:, None]
y = np.array([-1, -1, 1, 1, 1, 1, 1, -1, -1])
for rounds in (1, 3, 5):
    ensemble = adaboost_train(X, y, rounds, seed=0)
    print(rounds, adaboost_predict(ensemble, X))
for tree, alpha in ensemble[:3]:
    print(tree["threshold"], round(alpha, 2))
```

```text output
1 [-1 -1  1  1  1  1  1  1  1]
3 [ 1  1  1  1  1  1  1 -1 -1]
5 [-1 -1  1  1  1  1  1 -1 -1]
1.0 0.63
4.5 0.29
6.0 1.04
```

### Rules

- One generator for all rounds, `rng = np.random.default_rng(seed)`, and one draw in each: `rng.choice(N, size=N, p=weights)`.
- A tree without any mistake would get an infinite $\alpha$. Keep $\varepsilon$ between $10^{-10}$ and $1 - 10^{-10}$.
- If the vote is exactly 0, the answer is 1.

### Hints

<details>
<summary>Hint 1: who was wrong</summary>

The tree is grown on the rows that were drawn, but its mistakes are counted on all rows, with the weights they have now. `weights[wrong].sum()` with a mask is all it takes.

</details>

<details>
<summary>Hint 2: both cases in one line</summary>

`labels * predictions` is 1 where the tree is right and $-1$ where it is wrong. What has to stand in the exponent?

</details>

## Theory

### What the new weights do

Say $\varepsilon = 0.2$. Then $\alpha = \frac{1}{2} \ln 4 = 0.69$, and $e^{\alpha} = 2$. The wrong rows had 0.2 together, and get $0.2 \cdot 2 = 0.4$. The right ones had 0.8, and get $0.8 / 2 = 0.4$. This is so for every $\varepsilon$: afterwards both sides weigh the same. On the new weights, the last tree is no better than a coin, so the next one has to find something else.

### How much a tree has to say

$\alpha$ is large when $\varepsilon$ is small, 0 at $\varepsilon = 0.5$, and negative beyond it. A tree that is wrong most of the time votes against what it says, and that is a good use of it.

The formula was not guessed. AdaBoost lowers the loss $\sum_n e^{-y_n F(x_n)}$, where $F$ is the sum of the votes, and this $\alpha$ is the step at which the loss is smallest. So it is an early case of [gradient boosting](ensembles-full-boosting-loop), found before anybody had described it that way.

## Explanation

Two things get mixed up here. The tree learns from the rows that were drawn, where heavy rows come up several times. Its mistakes are judged on all rows. Judged on the drawn ones, $\varepsilon$ would be too small, since the tree knows them, and rows that were not drawn could never become heavier.

Drawing is one way to make a tree care about weights. The other is to count with them inside the tree: each row adds its weight to the shares in the Gini impurity, in place of 1. This is exact and needs no chance. `AdaBoostClassifier` in scikit-learn does it, because its trees can take weights.

A row with a wrong label is a trap for this method. It is wrong in each round, its weight grows and grows, and in the end the trees care about little else. Data with many such rows are better left to a forest.

## Afterwards

<details>
<summary>What does AdaBoost change between two rounds?</summary>

The weights of the rows. Those that the last tree got wrong become heavier, the others lighter, so the next tree looks at the mistakes.

</details>

<details>
<summary>How much weight do the wrong rows have together after a round?</summary>

One half. The last tree would then be no better than a coin, and the next one has to find something new.

</details>

<details>
<summary>Why does AdaBoost suffer from wrong labels?</summary>

A row with a wrong label is missed in every round, and its weight grows each time, until the trees work mainly on such rows.

</details>
