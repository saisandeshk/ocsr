---
name: research-zaremba-nonrecurrent-dropout
title: Noise between the layers, never along the memory (dropout in recurrent networks)
tags: [recurrent-networks, regularization, dropout]
difficulty: Intermediate
---

## Statement

[Dropout](dl-training-dropout) sets half of the numbers to 0 at random, so that a network cannot lean on single ones. In recurrent networks it did not work for years. The memory was hit again at each step, and after ten steps nothing was left of what the network was to remember. In 2014 somebody asked *which* arrows get the noise. Those that go up, from the input to the first layer, from layer to layer and to the output, may have it. The arrow from one step to the next may not.

```text
output       ┄┄>  o        o        o        ┄┄>  dropout
                  ┊        ┊        ┊        ──>  never
layer 2      ───> h ─────> h ─────> h ───>
                  ┊        ┊        ┊
layer 1      ───> h ─────> h ─────> h ───>
                  ┊        ┊        ┊
input             x        x        x
```

- `drop(x, p, rng)` sets each number of `x` to 0 with the probability $p$ and divides the others by $1 - p$. Draw `rng.random(x.shape)` once. A number stays if its draw is at least $p$.
- `stacked_rnn(xs, layers, p, rng)` runs several recurrent layers on top of each other. `xs` is $(T, N, D)$. `layers` has a tuple `(weight_ih, weight_hh, bias_ih, bias_hh)` for each layer, and `rnn_cell_forward` is there for one step of a layer. All memories start at 0. It returns the outputs, $(T, N, H)$, with $H$ the size of the last layer.

At each step, first drop from the input. Then go through the layers from the bottom to the top, and drop from what each layer passes *up*. What comes out at the top, after the drop, is the output.

### Example

One layer that keeps everything it gets. A small number goes in at step 0, in 10,000 separate rows. In how many of them does it still arrive at the output after 1, 5 and 20 steps? For comparison, the same with dropout on the memory too.

```python
def naive(xs, p, rng):
    h, out = np.zeros(xs.shape[1:]), []
    for x in xs:
        h = drop(np.tanh(drop(x, p, rng) + h), p, rng)
        out.append(h)
    return np.array(out)

keep = np.eye(1), np.eye(1), np.zeros(1), np.zeros(1)
xs = np.zeros((21, 10_000, 1))
xs[0] = 0.001
for out in (stacked_rnn(xs, [keep], 0.5, np.random.default_rng(0)),
            naive(xs, 0.5, np.random.default_rng(0))):
    print([f"{np.mean(out[t] != 0):.1%}" for t in (1, 5, 20)])
```

```text output
['25.4%', '25.7%', '25.2%']
['12.9%', '0.7%', '0.0%']
```

### Rules

- The memory that goes to the next step is the one *before* the drop.
- The draws come in the order of the text: for step 0 the input, layer 1, layer 2 and so on, then for step 1. There is a draw also for $p = 0$, and it changes nothing. $p$ is below 1.
- The layers may have different sizes.
- Nothing that is passed in gets changed.

### Hints

<details>
<summary>Hint 1: two values for one layer</summary>

After the cell of a layer, there are two uses for its new memory: up, and to the next step. Only one of them gets the noise. So you need two names.

</details>

<details>
<summary>Hint 2: what is kept between the steps</summary>

A list with one memory for each layer. Inside a step, a variable for what goes up runs from the input to the output.

</details>

## Theory

### Count the drops

Follow a piece of information that comes in at step $s$ and is used for the output at step $t$. It has to go up through all $L$ layers, whenever that happens. So it passes $L + 1$ arrows that go up, and is dropped or not $L + 1$ times. How far $s$ and $t$ are apart plays no part.

With noise on the memory as well, it passes $t - s$ more. For $p = 0.5$ and 20 steps, the chance to get through is $0.5^{20}$, one in a million.

In the example there is one layer, so two drops: $0.5^2 = 25\%$, after one step as well as after twenty.

### What about the division?

Dividing by $1 - p$ keeps the mean. On the memory, this makes things worse: the few numbers that survive double at each step, and after 20 steps a survivor is a million times as large. The mean is right, and no single row is.

## Explanation

The whole paper is one missing `drop`. In the solution, `hs[i]` is stored before `up` gets its noise.

With it, a language model could be much larger without learning its text by heart. On a well-known collection of news, the perplexity on new text fell from 114.5 to 78.4. PyTorch's `nn.LSTM(..., dropout=p)` does the same between the layers. The drops at the input and at the output are left to you.

There is a way to put noise on the memory all the same. *Variational dropout* draws one mask for each sentence and uses it at every step. A number that is out is out for the whole sentence, and one that is in is never hit. So nothing gets lost on the way.

The same question, noise on which arrow, comes back in transformers. There, dropout goes on what a layer *adds*, and [the way past the layers](txf-block-residual-connection) stays free of it.

## Afterwards

<details>
<summary>On which connections of a recurrent network does dropout do harm, and why?</summary>

On those from one step to the next. The memory is hit again at each step, and after a few steps nothing of it is left.

</details>

<details>
<summary>A network has 2 recurrent layers, with dropout on the arrows that go up. How often is a piece of information hit on its way over 50 steps?</summary>

Three times: at the input, between the layers and at the output. The number of steps plays no part.

</details>

<details>
<summary>How can one put dropout on the memory without losing it?</summary>

With the same mask at every step of a sentence. Then a number is either always there or never.

</details>
