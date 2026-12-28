---
name: systems-perf-magnitude-pruning
title: Which weights would nobody miss? (magnitude pruning)
tags: [performance, compression]
difficulty: Intermediate
---

## Statement

In a trained network, many weights are close to 0. What they add to the result is small, so one can throw them away, keep the others, and have a smaller model that says nearly the same. The rule is as plain as it sounds: the weights with the smallest absolute values go first. The question is what one compares: the weights of one layer with each other, or those of the whole network.

Write two functions. `sparsity` is the share of the weights that become 0, from 0 to 1.

- `magnitude_prune(weight, sparsity)` takes an array of any shape and returns a copy, in which the $k$ smallest weights by absolute value are 0, with $k = \lfloor \text{sparsity} \cdot \text{size} \rfloor$.
- `prune_together(weights, sparsity)` takes a dictionary of layers, and returns one with the same names and shapes. Here $k$ counts the weights of all layers together, and the $k$ smallest ones go, wherever they are.

### Example

Half of the weights are thrown away, once the small ones and once any. The numbers say how far the output is off. Below, two layers are pruned together, and the second one has smaller weights.

```python
rng = np.random.default_rng(0)
W = rng.standard_t(3, size=(200, 200))
x = rng.normal(size=200)
for V in (magnitude_prune(W, 0.5), W * (rng.random(W.shape) < 0.5)):
    print(f"{np.linalg.norm(V @ x - W @ x) / np.linalg.norm(W @ x):.0%}")

layers = {"first": rng.normal(size=(20, 50)), "last": rng.normal(size=(20, 5)) / 5}
for name, w in prune_together(layers, 0.5).items():
    print(name, f"{np.mean(w == 0):.0%}")
```

```text output
16%
69%
first 45%
last 99%
```

### Rules

- Of several weights with the same absolute value, those that come first go first: in one array row by row, and among layers in the order of the dictionary.
- The arrays that are passed in are not changed, and the results have their `dtype`.
- `prune_together` gets at least one layer.

### Hints

<details>
<summary>Hint 1: exactly k of them</summary>

A threshold is not enough if several weights are equal. `np.argsort` of the absolute values says which places come first, and `kind="stable"` keeps equal ones in their order.

</details>

<details>
<summary>Hint 2: all layers as one</summary>

What would the second function have to do if all layers were one long row? And how do you get the layers back from it?

</details>

## Theory

### Why the smallest?

If the inputs of a layer are about equally large and have little to do with each other, then a weight $w$ that is set to 0 changes the output by an amount whose square is about $w^2$. So the total error is smallest if the sum of the $w^2$ that go is smallest, and that is what the rule does. Trained weights have many small and a few large values, so half of them can hold only a few percent of that sum.

It is a rule of thumb. If an input is large, a small weight at it matters. Better methods weigh each weight by its input, or by how much the loss reacts to it.

### One threshold for all layers

If all layers are compared together, the pruning finds out by itself where there is something to spare. But layers differ in the size of their weights for reasons that have nothing to do with their importance. In the example, the small last layer loses most of its weights, only because its numbers are smaller. In a real network, a layer can lose all of them, and then nothing goes through any more.

## Explanation

The first function sorts places and not values, so that exactly $k$ weights go, even if many are equal. With integers or after rounding, that happens all the time.

In the second one everything is already there: the layers side by side are one array. In practice one prunes them together but guards each layer, for example by a largest share, or by dividing each layer by the size of its weights before they are compared.

A model with zeros is not faster by that alone. A graphics card multiplies by 0 as slowly as by any other number. To win something, one has to [store only what is left](compiler-sparse-kernels), or take the zeros out [in a pattern](compiler-structured-sparsity) that the hardware knows.

After pruning, a network is mostly [trained for a little while longer](systems-perf-iterative-pruning-schedule), so that the weights that are left can take over.

## Afterwards

<details>
<summary>Why are the weights with the smallest absolute value the ones to remove?</summary>

They add the least to the output. For inputs of about equal size, the error grows with the sum of the squares of the weights that go.

</details>

<details>
<summary>What can go wrong if all layers are pruned by one threshold?</summary>

A layer whose weights are small in general can lose nearly all of them, though it is as important as the others.

</details>
