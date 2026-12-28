---
name: research-ntm-content-weights
title: A memory with blurry addresses (Neural Turing Machine)
tags: [memory, attention, sequence-models]
difficulty: Advanced
---

## Statement

A computer writes to one cell of its memory, and reads from one. A network cannot learn that, because "cell 17 or cell 18" has no gradient. A *Neural Turing Machine* makes it soft. The memory $M$ has $N$ rows of $D$ numbers, and an address is a row of $N$ weights that add up to 1. If nearly all the weight lies on one row, it is as good as a cell number.

A network that controls the memory finds its next address in four moves. `w` is the last address, $(N,)$.

1. **By content.** Compare the `key`, $(D,)$, with each row: $K_i = \frac{M_i \cdot \text{key}}{\lVert M_i \rVert \lVert \text{key} \rVert + 10^{-8}}$. Then $c$ is the softmax of $\beta K$.
2. **Or from the last place.** The `gate` $g$ mixes both: $g\, c + (1 - g)\, w$.
3. **Move.** `shift` holds three probabilities, for one row back, for staying and for one row on. Each row gets its weight from its neighbors accordingly. Behind the last row comes the first one.
4. **Sharpen.** Raise every weight to the power `gamma`, and divide by the sum.

- `address(M, w, key, beta, gate, shift, gamma)` returns the new address, $(N,)$.
- `read(M, w)` returns the mean of the rows with these weights, $(D,)$.
- `write(M, w, erase, add)` returns the new memory, $(N, D)$. `erase` and `add` are $(D,)$. Row $i$ becomes $M_i \odot (1 - w_i\, \text{erase}) + w_i\, \text{add}$.

### Example

The network's program is set by hand here: write 60 rows, one after the other. Then find the first one again by its content, and read on from there. Each move goes one row on with a probability of only 95%. How large is the error in what is read?

```python
def copy(rows, gamma):
    M, w = np.zeros((128, 8)), np.eye(128)[0]
    on = np.array([0.0, 0.05, 0.95])
    for row in rows:
        M = write(M, w, np.ones(8), row)
        w = address(M, w, rows[0], 1.0, 0.0, on, gamma)
    w, out = address(M, w, rows[0], 50.0, 1.0, np.array([0.0, 1.0, 0.0]), 1.0), []
    for _ in rows:
        out.append(read(M, w))
        w = address(M, w, rows[0], 1.0, 0.0, on, gamma)
    return np.array(out)

rows = np.random.default_rng(0).choice([-1.0, 1.0], size=(60, 8))
for gamma in (1.0, 2.0, 5.0):
    wrong = np.mean(np.sign(copy(rows, gamma)) != rows)
    print(f"gamma {gamma}: {wrong:.0%} of the signs are wrong")
```

```text output
gamma 1.0: 22% of the signs are wrong
gamma 2.0: 0% of the signs are wrong
gamma 5.0: 0% of the signs are wrong
```

### Rules

- `shift` is $(p_{-1}, p_0, p_{+1})$. With $(0, 0, 1)$, the weight of row 3 goes to row 4.
- A row of zeros has the similarity 0.
- $\beta$ may be in the hundreds. Nothing overflows.
- `write` returns a new array. Nothing that is passed in gets changed.

### Hints

<details>
<summary>Hint 1: moving a whole row of weights</summary>

`np.roll(w, 1)` moves every weight one place on, and the last one to the front. The result of step 3 is a sum of three such rows.

</details>

<details>
<summary>Hint 2: erase and add, for all rows at once</summary>

For each row $i$ and each column $d$, the factor is $1 - w_i\, e_d$. Such a table of all products is `np.outer`.

</details>

## Theory

### Why it needs both ways to find a place

By content, one finds *what* one looks for, wherever it lies. Whoever stores a list needs something else: "the row after this one", whatever it holds. The shift does this. The machine of the example uses both, content to get back to the beginning, and moves to go through the list.

### Why the address has to be sharpened

A move that is right with 95% leaves 5% of the weight behind. After 60 moves, the weight is spread over several rows, and what is read is a mix of neighbors. A mistake that is small in each step adds up.

Raising to a power makes large weights larger in proportion. For two rows with 0.95 and 0.05, the quotient is 19. With $\gamma = 2$ it becomes 361. So the blur is removed at every step, before it can grow. This is the same thing that a digital computer does: it does not work with exact voltages, but it brings them back to 0 or 1 after each step.

## Explanation

All four moves are smooth, so the gradient goes through them to whatever has set `key`, `beta`, `gate`, `shift` and `gamma`: a small network, which learns to program the memory. In the paper it learned to copy rows of up to 20 entries, and could then copy much longer ones. An [LSTM](seq-rnn-lstm-cell-forward) with the same training failed beyond 20. It had learned to remember 20 things, and not how one copies.

`erase` comes before `add`. With `erase = 0`, the new content is added on top of the old one, which allows counting. With `erase = 1` and a sharp address, it is replaced.

Such machines are hard to train, and nobody builds them in this form today. What has stayed is the reading by content. It is [attention](seq-attention-scaled-dot-product), with $\beta$ as the temperature: queries, keys, and a memory in which each word writes one row that is never erased.

## Afterwards

<details>
<summary>What is an address in a Neural Turing Machine?</summary>

A weight for every row of the memory. All weights add up to 1, and reading takes the mean of the rows with them.

</details>

<details>
<summary>In which two ways does it find the next place?</summary>

By content, with the row that is most similar to a key. Or by moving from the last place, one row on or back.

</details>

<details>
<summary>What is the sharpening good for?</summary>

Every move blurs the address a little. Without sharpening, the blur grows from step to step, until the weights are spread over many rows.

</details>
