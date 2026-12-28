---
name: classification-weighted-bce
title: When the rare ones matter more
tags: [machine-learning, loss, imbalanced-data]
difficulty: Beginner
---

## Statement

One payment in a hundred is a fraud. A model that calls every payment honest is right 99% of the time, and useless. With the [ordinary loss](classification-bce-loss), the 99 honest ones outvote the single fraud in every step of the training. The simplest remedy is to let a fraud count more.

Write `weighted_bce_loss(p, y, class_weights)`. `class_weights` is a dict with the weight of each class, such as `{0: 1.0, 1: 10.0}`. Each example multiplies its part of the loss by the weight of its *true* class:

$$-\frac{1}{N} \sum_n c_{y_n} \Big( y_n \ln p_n + (1 - y_n) \ln(1 - p_n) \Big)$$

`p` holds the predicted probabilities of class 1, `y` the truth, 0 or 1, both in the same shape. Return a `float`.

### Example

Nine honest payments and a fraud, and a model that gives every payment a probability of 0.1. Unweighted, this is the best that one number can do. With ten times the weight on the fraud, one half is much better.

```python
y = np.array([0] * 9 + [1])
for p in (0.1, 0.5):
    same = np.full(10, p)
    losses = [weighted_bce_loss(same, y, {0: 1.0, 1: w}) for w in (1.0, 10.0)]
    print(p, np.round(losses, 3))
```

```text output
0.1 [0.325 2.397]
0.5 [0.693 1.317]
```

### Rules

- Divide by the number of examples $N$, not by the sum of the weights.
- Keep $p$ between $10^{-12}$ and $1 - 10^{-12}$, so that the result is finite.
- Nothing that is passed in gets changed.

### Hints

<details>
<summary>Hint 1: a weight for every example</summary>

You need an array as long as `y` that holds the weight of the class of each example. `np.where` can choose between two numbers at every place.

</details>

<details>
<summary>Hint 2: whose class?</summary>

The weight goes by the truth, not by what the model says. Otherwise the model could choose its own weights.

</details>

## Theory

### What a weight does

A weight of 10 on a fraud is the same as having it ten times in the data. So the model behaves as if frauds were more frequent. In the example, one fraud with the weight 10 stands against nine honest payments, and the best single number is $\frac{10}{19} = 0.53$ and no longer 0.1.

This is the price: the probabilities are no longer probabilities. If the model says 0.5, the chance of a fraud is still about one in ten. In general, the weight $c$ multiplies the odds by $c$. Whoever knows it can undo it: divide the predicted odds by $c$.

### Weights or a lower threshold

Instead of teaching the model that frauds are frequent, you can train it as usual and raise the alarm at 0.1 in place of 0.5. For a model such as logistic regression this often does the same, the probabilities stay honest, and the threshold can be changed at any time without training again. Weights help when a model would otherwise not learn the rare class at all.

## Explanation

`np.where(y == 1, class_weights[1], class_weights[0])` turns the dict into an array. After that, it is the ordinary loss with one more factor.

By which number one divides is a matter of taste, and libraries differ. `torch.nn.CrossEntropyLoss(weight=...)` divides by the sum of the weights in the batch. `torch.nn.BCEWithLogitsLoss(pos_weight=...)` divides by $N$, as here. The direction of the gradient is the same, but its length is not, so a learning rate does not carry over from one to the other.

`class_weight="balanced"` in scikit-learn gives each class the weight $\frac{N}{K \cdot N_k}$: together, all classes then count the same.

## Afterwards

<details>
<summary>What does a class weight of 10 do to the probabilities that a model predicts?</summary>

It makes them too large. The odds come out about ten times too high, as if the class were ten times as frequent.

</details>

<details>
<summary>A class is rare and important. What can you do instead of weighting the loss?</summary>

Train as usual and lower the threshold at which you act. The probabilities stay honest, and the threshold can be changed later without training again.

</details>
