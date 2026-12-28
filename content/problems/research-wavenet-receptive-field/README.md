---
name: research-wavenet-receptive-field
title: How far back it hears, and how to write one more sample (dilated stacks)
tags: [audio, convolution, inference]
difficulty: Advanced
---

## Statement

One second of speech has 16,000 values. WaveNet writes them one after the other, and each one depends on some thousand values before it. How can a network look so far back with 30 small layers? And how can it be fast enough, if every new value sends it through all the old ones again?

The first answer is *dilation*. Each layer sees two values, the present one and one that lies $d$ steps back, and $d$ doubles from layer to layer: 1, 2, 4, up to 512. Then it begins again at 1.

The second answer is a queue. Layer $l$ computes

$$\text{out}_t = \tanh\!\left( a_l\, \text{in}_t + b_l\, \text{in}_{t - d_l} \right)$$

$\text{in}_{t - d}$ was computed $d$ steps ago already. If each layer keeps its last $d$ inputs, a new value costs one small step per layer, however far back the network hears.

- `wavenet_receptive_field(dilations, kernel=2)` returns how many values of the input one output depends on, itself included. `kernel` is the number of values that each layer sees, $d$ steps apart.
- `Stream(weights, dilations)` is a stack of such layers with `kernel` 2. `weights` is $(L, 2)$, with the row $(a_l, b_l)$ for layer $l$. The output of a layer is the input of the next. `push(x)` takes the next value of the sound and returns the output of the last layer at this step, as a `float`.

Before the beginning, there was silence: all earlier values are 0, in every layer.

### Example

WaveNet's 30 layers hear almost 200 milliseconds. Without the queues, each new value would need all of them again. Then a small stack: it gets one impulse, and answers for exactly eight steps.

```python
dilations = [2**i for i in range(10)] * 3
field = wavenet_receptive_field(dilations)
print(field, f"values, {field / 16:.0f} ms, work without queues {30 * field:,}")

stream = Stream(np.array([[1.0, 0.9], [1.0, 0.7], [1.0, 0.5]]), [1, 2, 4])
print([round(stream.push(x), 2) for x in (1.0, 0, 0, 0, 0, 0, 0, 0, 0, 0)])
print([wavenet_receptive_field([1, 2, 4], kernel) for kernel in (2, 3)])
```

```text output
3070 values, 192 ms, work without queues 92,100
[0.57, 0.55, 0.45, 0.43, 0.31, 0.3, 0.24, 0.23, 0.0, 0.0]
[8, 15]
```

### Rules

- With no layers, the field is 1, and `push` returns its input.
- `push` must not go through old values: its work depends on the number of layers alone, also for a dilation of 100,000.
- Two streams know nothing of each other. `weights` is not changed.

### Hints

<details>
<summary>Hint 1: count one layer after the other</summary>

The last layer looks $d$ steps back. The layer below looks further back from there. What does each layer add to the reach?

</details>

<details>
<summary>Hint 2: a queue of fixed length</summary>

A `collections.deque` with `maxlen=d` throws out its oldest entry when a new one comes. Filled with $d$ zeros at the start, its first entry is always the value from $d$ steps ago. Read it before you append.

</details>

## Theory

### Adding up the reach

A layer with $k$ values, $d$ steps apart, looks $(k - 1)\, d$ steps back. Behind each other, the ways add up:

$$1 + (k - 1) \sum_l d_l$$

For 1, 2, 4, …, 512 the sum is 1,023. Ten layers without dilation would hear 11 values, with it they hear 1,024. Thirty layers in three such blocks hear 3,070. It is worth repeating the blocks, because more layers can compute more, and a dilation of 1,024 and beyond brings less for sound.

### What the queue saves

Without it, every new value takes 30 layers for about 3,000 steps, some 92,000 small computations. With it, there are 30. For one second of sound, that is the difference between 1.5 billion and half a million.

The memory is the sum of all dilations, 3,069 numbers. This is exactly what has to be known of the past, so it cannot be less.

## Explanation

`Stream` is the third time that the same idea comes up. A recurrent network carries its memory along. [A language model keeps keys and values](inf-kv-autoregressive-cache). A stack of convolutions keeps its last inputs. In training, all values are known, and one computes [whole signals at once](research-tcn-causal-conv1d). While writing, one goes step by step, and never computes anything twice.

The mistake to look for is the order inside `push`. If the new value is appended before the old one is read, the distance is $d - 1$. With $d = 1$, the layer then sees the present value twice. An impulse shows it at once.

The first WaveNet did not have the queues, and needed about a minute for a second of speech. Later networks for speech gave up writing one value after the other.

The real network has many numbers per step in place of one, gates in every layer, and a way past each layer. For the queues, this changes nothing: they hold vectors.

## Afterwards

<details>
<summary>Ten layers see two values each, with the dilations 1, 2, 4, …, 512. How far do they hear?</summary>

1,024 values: 1 plus the sum of the dilations, 1,023.

</details>

<details>
<summary>What does each layer of a dilated stack have to remember, so that a new output costs only one step per layer?</summary>

Its own last $d$ inputs, where $d$ is its dilation.

</details>
