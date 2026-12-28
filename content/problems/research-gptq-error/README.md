---
name: research-gptq-error
title: The error that nobody sees
tags: [quantization, linear-algebra]
difficulty: Intermediate
---

## Statement

A rounded weight is a bit off. Is that bad? It depends on what it is multiplied with. A weight whose input is nearly always 0 can be off by a lot, and nobody will notice. So one should not ask how far the weights moved, but how far the *outputs* did, on inputs as they really occur.

For one output $y = w \cdot x$ and a table $X$ of $N$ typical inputs, the mean squared error of the output after replacing $w$ by $w'$ is

$$E = \frac1N \sum_{n} \big(x_n \cdot (w' - w)\big)^2 = (w' - w)^\top H\, (w' - w), \qquad H = \frac1N X^\top X$$

$H$ is a small table that holds everything that matters about the inputs. The inputs themselves can be thrown away.

Write

- `collect(batches)`: $H$ as a $(D, D)$ array, from an iterable of input tables $(n_i, D)$ of different lengths, that is gone through once. Never hold more than one batch.
- `output_error(W, W2, H)`: for a layer $y = W x$ with $M$ outputs, the error $E$ of each output, shape $(M,)$. `W` and `W2` are $(M, D)$.

### Example

Two ways to round the same weights. Both move them equally far, and one of them does a hundred times the damage.

```python
rng = np.random.default_rng(0)
X = rng.normal(size=(1000, 2)) * [10.0, 1.0]
H = collect([X[:300], X[300:]])
W = np.array([[1.0, 1.0]])
for W2 in ([[1.1, 1.0]], [[1.0, 1.1]]):
    print(np.sum((W2 - W) ** 2).round(3), output_error(W, np.array(W2), H).round(4))
```

```text output
0.01 [1.0398]
0.01 [0.0096]
```

### Rules

- The batches count by their rows: a batch with twice as many rows counts twice.
- `output_error` needs no loop over the outputs.
- Nothing that is passed in gets changed.

### Hints

<details>
<summary>Hint 1: a sum over all rows</summary>

$X^\top X$ is a sum over the rows of $X$. So the sum over all batches is that of the whole table. What has to be counted beside it?

</details>

<details>
<summary>Hint 2: a square with a table in the middle</summary>

For a row $d$, $d^\top H d$ is the sum over $(d H) \cdot d$, element by element. For all rows of a table at once, that is one matrix product, one product by elements, and one sum along an axis.

</details>

## Theory

### Where H comes from

Write $d = w' - w$. Then $(x_n \cdot d)^2 = d^\top x_n x_n^\top d$. Only $x_n x_n^\top$ depends on the input, so the mean can be taken over it alone:

$$E = d^\top \Big( \frac1N \sum_n x_n x_n^\top \Big) d = d^\top H d$$

The entry $H_{ii}$ says how large input $i$ is, squared and on average. So $d_i^2 H_{ii}$ is the damage that weight $i$ does by itself. The entry $H_{ij}$ says how much the inputs $i$ and $j$ go together. If it is large, an error in weight $i$ can be made up for by weight $j$. That is what the [next step](research-gptq-quantize) uses.

### Why this is called a Hessian

For the loss $\frac1N\sum (x_n \cdot w' - y_n)^2$ around the point where it is 0, the table of second derivatives is $2H$. The methods OBS, OBQ and GPTQ get their names and their formulas from there.

## Explanation

`collect` keeps a sum and a count. A mean of the means of the batches would be wrong for batches of different sizes.

For a layer with 4,096 inputs, $H$ has 17 million entries, however many texts were read. 128 texts of 2,048 tokens are a usual choice. They should look like what the model will see: a table that was made with English prose says little about programs.

A comparison of two methods by the error of the *weights* can rank them the wrong way round. Compare the outputs, or better still, the loss of the model.

## Afterwards

<details>
<summary>Why is the distance between the old and the rounded weights a bad measure of the damage?</summary>

It treats all weights alike. What counts is how much the output changes, and that depends on how large the inputs of each weight are and how they go together.

</details>

<details>
<summary>What does one have to keep of the inputs to compute the error of the output for any rounding?</summary>

The table $H = X^\top X / N$, whose size depends only on the number of inputs of the layer. The texts themselves are not needed any more.

</details>
