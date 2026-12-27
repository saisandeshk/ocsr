---
name: dist-all-reduce
title: A sum for everyone, around a ring
tags: [distributed, collectives]
difficulty: Intermediate
---

## Statement

$P$ GPUs, called *ranks* and numbered from 0, each hold a row of $n$ numbers, for example the gradients of a part of the batch. At the end, each should hold the sum of all rows. This is an *all-reduce*. Sending every row to one GPU makes this one the bottleneck. In a *ring*, each rank only ever sends to the next one, and all send at the same time.

Every rank cuts its row into $P$ equal pieces, numbered from 0. Then come two phases of $P - 1$ steps each. All ranks and pieces are counted modulo $P$.

1. **Add.** In step $t = 0, 1, \dots, P - 2$, rank $r$ sends its piece $r - t$ to rank $r + 1$, which adds it to its own piece of this number.
2. **Pass on.** In step $t = 0, 1, \dots, P - 2$, rank $r$ sends its piece $r + 1 - t$ to rank $r + 1$, which puts it in the place of its own.

Write `ring_all_reduce(buffers)`. `buffers` is $(P, n)$, with the row of rank $r$ in row $r$, and $n$ can be divided by $P$. Return a list of what the ranks hold after each step, $2(P - 1)$ arrays of the shape $(P, n)$.

### Example

Three ranks with three numbers. After two steps, each rank has one number that is complete: 222, 333 or 111. The other two steps hand these around.

```python
buffers = np.array([[1, 2, 3], [10, 20, 30], [100, 200, 300]])
for held in ring_all_reduce(buffers):
    print(held.tolist())
```

```text output
[[1, 2, 303], [11, 20, 30], [100, 220, 300]]
[[1, 222, 303], [11, 20, 333], [111, 220, 300]]
[[111, 222, 303], [11, 222, 333], [111, 220, 333]]
[[111, 222, 333], [111, 222, 333], [111, 222, 333]]
```

### Rules

- In each step, all ranks send at the same moment. What a rank sends is what it held before the step.
- With a single rank, nothing is sent, and the list is empty.
- `buffers` is not changed, and the arrays in the list do not share memory with each other.

### Hints

<details>
<summary>Hint 1: which numbers are piece k?</summary>

With $c = n / P$ numbers in a piece, piece $k$ is `row[k * c : (k + 1) * c]`. It gets shorter if you give the array the shape $(P, P, c)$ first: rank, piece, number.

</details>

<details>
<summary>Hint 2: at the same moment</summary>

If you change the row of rank 1 and then read what rank 1 sends, you may read something new. Where can you take the old values from?

</details>

<details>
<summary>Hint 3: from the receiver's side</summary>

Rank $r$ gets from rank $r - 1$. So which piece does it get in step $t$? In Python, `(r - 1 - t) % P` is never negative.

</details>

## Theory

### What each rank sends

A rank sends one piece of $n / P$ numbers in each of the $2(P - 1)$ steps, so

$$2 \cdot \frac{P - 1}{P} \cdot n$$

numbers in total. That is a little less than $2n$, no matter how many ranks there are. If all rows went to one rank and came back, this one would have to receive $(P-1) \cdot n$ numbers and send as many. With 64 GPUs the ring is 64 times faster, as long as the rows are long.

For short rows it is not. Each step also has a fixed delay before the first byte arrives, and the ring has $2(P-1)$ steps, one after the other. A tree has only about $2 \log_2 P$ steps, but sends the whole row in each. So libraries choose by the size: trees for small messages, rings for large ones.

### Two phases with names of their own

After the first phase, each rank holds one piece of the sum and nothing else that is of use. This is called a *reduce-scatter*. The second phase is an *all-gather*: everyone gets all pieces. An all-reduce is one after the other. Often one needs only half of it, for example when [each GPU keeps a slice of the optimizer](systems-distributed-zero-optimizer-state-sharding).

## Explanation

Follow piece 2 in the example. Rank 2 sends it in the first step to rank 0, which adds its own and passes the sum on to rank 1. There it is complete, after $P - 1$ steps. Each piece makes such a way, starting at another rank, so that every connection carries exactly one piece in each step.

The copy in each step is there because all ranks send at once. Without it, a value could travel through several ranks in one step.

Sums of floats depend on the order in which one adds. In a ring, each piece is added in another order, beginning at another rank. All ranks still end with the same bits, because each piece is completed at one place and then copied. With another number of ranks, the last digits may differ.

## Afterwards

<details>
<summary>How much does each rank send in a ring all-reduce of n numbers, with many ranks?</summary>

Almost $2n$ numbers, and this hardly depends on the number of ranks.

</details>

<details>
<summary>Of which two phases does a ring all-reduce consist, and what does each rank hold after the first one?</summary>

A reduce-scatter and an all-gather. After the first, each rank holds one piece of the finished sum.

</details>

<details>
<summary>For which messages is a ring a bad choice?</summary>

For short ones on many ranks. Its $2(P - 1)$ steps each have a fixed delay, and this counts more than the few bytes.

</details>
