---
name: perceptron-perceptron-learning-rule
title: Learn only from mistakes, and make few of them (perceptron)
tags: [classification, neural-networks, online-learning]
difficulty: Beginner
---

## Statement

The first machine that learned from examples, in 1957, had one rule. It looks at an example and answers yes or no. If the answer is right, it does nothing. If it is wrong, it adds the example to its weights, or subtracts it:

$$\text{if } y_i\,(w \cdot x_i + b) \le 0: \qquad w \leftarrow w + y_i x_i, \quad b \leftarrow b + y_i$$

There is a theorem about this rule that is still surprising. If some line separates the two classes, the number of mistakes is limited, and the limit does not depend on how many examples there are. A machine can go through a million rows, make a few dozen mistakes, and then never one again.

- `perceptron_train(X, y, rounds)` starts with zeros and goes through the rows in their order, at most `rounds` times. It stops after a round without a mistake. It returns `(w, b, mistakes)`: the weights, $(D,)$, the constant as a `float`, and how many mistakes it made in all, as an `int`. `X` is $(N, D)$, and `y` is $(N,)$ with $-1$ and $1$.
- `most_mistakes(X, y, w, b)` takes *any* $w$ and $b$ that separate the classes without a mistake. With the longer rows $z_i = (x_i, 1)$ and the longer weights $v = (w, b)$, it returns the limit of the theorem as a `float`:

$$\left( \frac{R}{\gamma} \right)^2, \qquad R = \max_i \lVert z_i \rVert, \qquad \gamma = \min_i \frac{y_i\, v \cdot z_i}{\lVert v \rVert}$$

### Example

Points with ten columns. The label says whether the first is larger than the second, and rows for which this is a close call are left out. A hundred times as many rows make two or three times as many mistakes. A smaller gap makes it harder.

```python
rng = np.random.default_rng(0)
for gap in (0.5, 0.1):
    for N in (100, 10_000):
        X = rng.uniform(-1, 1, size=(3 * N, 10))
        X = X[np.abs(X[:, 0] - X[:, 1]) > gap][:N]
        y = np.where(X[:, 0] > X[:, 1], 1, -1)
        w, b, mistakes = perceptron_train(X, y, rounds=300)
        limit = most_mistakes(X, y, np.array([1.0, -1.0] + [0.0] * 8), 0.0)
        print(gap, N, "mistakes", mistakes, "of at most", int(limit))
```

```text output
0.5 100 mistakes 8 of at most 55
0.5 10000 mistakes 12 of at most 63
0.1 100 mistakes 44 of at most 1025
0.1 10000 mistakes 124 of at most 1705
```

### Rules

- A score of exactly 0 counts as a mistake. So the first row always is one.
- `most_mistakes` is only called with a $w$ and $b$ that separate the classes.
- Nothing that is passed in gets changed.

### Hints

<details>
<summary>Hint 1: when to stop</summary>

Count the mistakes of each round on its own. A round without any has not changed the weights, so the next one would not either.

</details>

<details>
<summary>Hint 2: the constant is a weight, too</summary>

`np.column_stack([X, np.ones(len(X))])` makes the longer rows. After that, the formula has no $b$ any more.

</details>

## Theory

### Why the number of mistakes is limited

Let $v^*$ be a perfect separator of length 1 with the room $\gamma$: $y_i\, v^* \cdot z_i \ge \gamma$ for all rows. Watch two numbers while the machine learns.

The first is $v \cdot v^*$. Each mistake adds $y_i\, z_i \cdot v^*$, which is at least $\gamma$. After $M$ mistakes it is at least $M \gamma$.

The second is $\lVert v \rVert^2$. Each mistake adds $2 y_i\, v \cdot z_i + \lVert z_i \rVert^2$. The first part is not positive, since it *was* a mistake. So it grows by at most $R^2$, and after $M$ mistakes it is at most $M R^2$.

A dot product with a vector of length 1 is never longer than the vector itself:

$$M \gamma \;\le\; v \cdot v^* \;\le\; \lVert v \rVert \;\le\; \sqrt{M}\, R \quad\Rightarrow\quad M \le \left( \frac{R}{\gamma} \right)^2$$

The number of rows appears nowhere. What makes a problem hard is a narrow gap, not a long table.

## Explanation

There is no learning rate, and that is no omission. If one starts at 0, a rate $\eta$ multiplies all weights by $\eta$ and changes no answer.

If no line separates the classes, the rule never comes to rest. For the famous "exactly one of the two", it goes around in circles forever, and the last weights are no better than any others. This limit was the reason why the field lost interest in 1969. The answer came with a [second layer](problem-118-two-layer-mlp-forward).

One gets a much better machine for data that are not separable with a small change: return the *mean* of all weights that occurred on the way, and not the last ones.

Two later methods differ in little. A support vector machine also learns from rows that are right but [too close to the border](problem-55-linear-svm-hinge-loss). Logistic regression learns a little from every row, the more the wronger it is. The perceptron takes the first line that works, wherever it lies in the gap.

## Afterwards

<details>
<summary>What does the perceptron do with a row that it answers correctly, and what with a wrong one?</summary>

With a right one, nothing. A wrong one is added to the weights, with the sign of its label.

</details>

<details>
<summary>On what does the largest possible number of mistakes depend?</summary>

On the size of the rows and the width of the gap between the classes, $(R/\gamma)^2$. The number of rows does not matter.

</details>

<details>
<summary>What happens if no line separates the classes?</summary>

It never comes to rest. Each round has mistakes, and the weights go around in circles.

</details>
