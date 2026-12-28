---
name: research-lora-param-count
title: A few million numbers beside billions
tags: [fine-tuning, counting, low-rank]
difficulty: Beginner
---

## Statement

[LoRA](rl-alignment-lora-low-rank-adapters) puts two thin matrices beside a frozen one. But a model has hundreds of matrices. Which of them get such a pair, and how thin should it be? That decides how much the model can learn, and how large the file is that you send around afterwards.

A model is given as a dict from names to shapes, like `"layers.3.attention.q": (4096, 4096)`. A shape is `(out, in)`. A matrix gets a pair if the last part of its name, what stands behind the last point, is one of the `targets`. With the rank $r$, the pair has the shapes $(r, \text{in})$ and $(\text{out}, r)$.

- `trained(shapes, targets, rank)` returns the number of all numbers in these pairs. If no matrix fits, raise a `ValueError`: then nothing would be trained.
- `best_rank(shapes, targets, budget)` returns the largest rank with which at most `budget` numbers are trained, at least 0. The rank is never larger than the smaller side of the smallest target: a thicker pair could not do more.
- `file_size(shapes, targets, rank, itemsize=2)` returns the bytes of the file with all pairs.

### Example

A model with 32 blocks. With pairs for two matrices of each block, less than a thousandth of all weights is trained.

```python
shapes = {"embed": (32_000, 4096)}
for i in range(32):
    for name in ("q", "k", "v", "o"):
        shapes[f"layers.{i}.attention.{name}"] = (4096, 4096)
    shapes[f"layers.{i}.mlp.up"] = (11_008, 4096)
    shapes[f"layers.{i}.mlp.down"] = (4096, 11_008)

total = sum(a * b for a, b in shapes.values())
for targets in (["q", "v"], ["q", "k", "v", "o", "up", "down"]):
    n = trained(shapes, targets, rank=8)
    size = file_size(shapes, targets, rank=8) / 1e6
    print(f"{n:,} of {total:,}, {n / total:.2%}, {size:.0f} MB")
print(best_rank(shapes, ["q", "v"], budget=50_000_000))
```

```text output
4,194,304 of 5,164,236,800, 0.08%, 8 MB
16,121,856 of 5,164,236,800, 0.31%, 32 MB
95
```

### Rules

- All results are of type `int`. `rank` is at least 1 in `trained` and `file_size`.
- A name without a point is its own last part.
- `best_rank` raises the same error as `trained` if nothing fits.

### Hints

<details>
<summary>Hint 1: the last part of a name</summary>

`name.rsplit(".", 1)[-1]` is what stands behind the last point, or the whole name if there is none. Why is `name.endswith("q")` not good enough?

</details>

<details>
<summary>Hint 2: no search needed</summary>

The number of trained weights is proportional to the rank. How many does a rank of 1 have?

</details>

## Theory

### In plus out, times the rank

A full matrix has $\text{out} \cdot \text{in}$ numbers, a pair has $r \cdot (\text{in} + \text{out})$. For 4096 by 4096 and $r = 8$, that is 65,536 against 16.8 million, 256 times fewer. The larger the matrix, the larger the saving.

The memory is saved three times: there is no gradient for frozen weights, and the optimizer remembers nothing about them. So instead of 16 bytes for each weight, training takes 2 for a frozen one.

### Which matrices?

The first paper gave pairs to queries and values only. Later work found that it is better to spread the same budget over *all* matrices, the feed-forward part included, with a smaller rank for each. The rank itself matters less than one would think: for teaching a style or a format, 8 is enough. For new knowledge, one needs much more, and then the full training may be the better choice.

## Explanation

The file with the pairs is so small that one can keep a hundred of them, one for each task or customer, beside a single model. [Using them](rl-alignment-full-finetune-vs-lora-comparison) in the same batch is possible too.

A `target` that fits nothing is a common mistake: the names differ from model to model. Some libraries train nothing then and say nothing.

Comparing the last part of the name as a whole prevents surprises. With `endswith("o")`, a matrix called `proto` would get a pair as well.

## Afterwards

<details>
<summary>How many numbers does LoRA train for a matrix with a inputs and b outputs?</summary>

The rank times (a + b), instead of a times b.

</details>

<details>
<summary>How can one use a fixed budget of trained weights best with LoRA?</summary>

Spread it over all matrices of the model with a small rank, rather than giving a few of them a large one.

</details>
