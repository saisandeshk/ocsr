---
name: lm-steering-vectors
title: "Steering: push a model along a direction"
tags: [interpretability, steering, residual-stream, llm]
difficulty: Intermediate
---

## Statement

Many properties of a text lie in the residual stream as a direction: friendly or not, true or false, French or English. To find one, collect the activations of texts with the property and of texts without it, and subtract the two means. What both groups share cancels, and the difference remains.

With such a direction $v$ you can change how a model behaves, with no training: add it to the stream while the model is writing, or take it out.

$$h' = h + \alpha v \qquad\qquad h' = h - \frac{h \cdot v}{v \cdot v}\, v$$

- `steering_vector(pos_acts, neg_acts, normalize=True)` takes activations with the property `(P, d)` and without `(M, d)`. It returns the difference of the two means, `(d,)`, scaled to length 1 unless `normalize` is `False`.
- `apply_steering(resid, v, alpha, positions=None)` returns the stream `(T, d)` with `alpha * v` added at the listed positions, or at all of them for `None`.
- `remove_direction(resid, v)` returns the stream `(T, d)` without any part along `v`, by the second formula.

### Example

The direction has length 1, so with `alpha=5` the last word moves by 5 along it. After the removal, no row has anything left along $v$, and what is at a right angle to it has not changed.

```python
pos = np.array([[3.0, 6.0], [5.0, 4.0]])
neg = np.array([[0.0, 2.0], [2.0, 0.0]])
v = steering_vector(pos, neg)
print(v)
resid = np.array([[1.0, 0.0], [0.0, 1.0], [2.0, 1.0]])
steered = apply_steering(resid, v, alpha=5.0, positions=[2])
print(steered)
print((steered @ v).round(2))
print(np.abs(remove_direction(steered, v) @ v).round(2))
```

```text output
[0.6 0.8]
[[1. 0.]
 [0. 1.]
 [5. 5.]]
[0.6 0.8 7. ]
[0. 0. 0.]
```

### Rules

- The two groups can have different sizes.
- Two groups with the same mean give a vector of zeros, not `nan`.
- `remove_direction` works for a `v` of any length. A `v` of zeros removes nothing.
- The stream that is passed in stays as it was.

### Hints

<details>
<summary>Hint 1: a mean of each group</summary>

Which axis of `(P, d)` goes away in the mean? Why can you not subtract the arrays and take the mean afterwards?

</details>

<details>
<summary>Hint 2: how far along</summary>

$h \cdot v$ says how far a row goes along $v$, if $v$ has length 1. You need one such number per row, and a matrix product gives all of them at once.

</details>

<details>
<summary>Hint 3: shapes for the subtraction</summary>

One number per row is `(T,)`, and what you subtract is `(T, d)`: each number times the same `v`. Which shape must the numbers have so that broadcasting does it?

</details>

## Explanation

The difference of means is a crude method that works well. A [linear probe](lm-linear-probe) finds a direction as well, but it looks for the best cut, and that can lean on a side effect. For steering, the difference of the means is often the better choice, since it shows how the activations really move from one group to the other.

The length matters as much as the direction. A stream has a usual length at each layer. A push that is small compared with it does nothing, and one of the same size makes the model write nonsense. Since $v$ has length 1, `alpha` can be compared with the length of the stream directly.

To remove a direction is a projection. If you leave out the division by $v \cdot v$, it is only right for a vector of length 1. For a longer one, too much is subtracted, and the row ends up on the other side.

Such edits have real effects. In several open chat models, refusing a request was found to hang on a single direction: without it they refuse almost nothing, and with it added they refuse harmless questions. In PyTorch, the edits are made by a forward hook on a layer, which returns the changed output.

## Afterwards

<details>
<summary>How do you find a steering vector?</summary>

Mean of the activations with the property minus the mean of those without it, at one layer.

</details>

<details>
<summary>How do you remove a direction v from a vector h?</summary>

Subtract its projection: $\frac{h \cdot v}{v \cdot v} v$. What remains is at a right angle to $v$.

</details>

<details>
<summary>What does steering show that a probe does not?</summary>

That the model uses the direction. The output changes when the direction is changed. A probe only shows that the information can be read.

</details>
