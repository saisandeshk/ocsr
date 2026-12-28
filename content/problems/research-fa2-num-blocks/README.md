---
name: research-fa2-num-blocks
title: A core for each head, or for each piece of a head
tags: [attention, gpu, papers]
difficulty: Intermediate
---

## Statement

A GPU has about a hundred *cores* that work side by side. Each takes one job, and a job cannot be shared. If there are more jobs than cores, they are done in rounds, and a round lasts as long as its longest job.

Attention over $n$ tokens, for a batch of sequences with several heads each, can be cut into jobs in two ways. The queries of each head are handled in blocks of `block` rows, and one core needs one *unit* of time for one block.

- **By head.** Each head of each sequence is a job. It takes as many units as the head has blocks. The first FlashAttention did it like this.
- **By block.** Each block of each head is a job of its own and takes one unit. This is what FlashAttention-2 does.

Write three functions.

- `num_blocks(n, block)`: how many blocks `n` rows of queries make. A smaller last block counts as a whole one.
- `units_by_head(batch, heads, n, block, cores)`: how many units the whole attention takes if the work is cut by head.
- `units_by_block(batch, heads, n, block, cores)`: the same if it is cut by block.

### Example

An A100 has 108 cores. A long text alone in its batch, with 8 heads, leaves 100 of them without work if each head is a job.

```python
for batch in (1, 13, 14, 64):
    work = (batch, 8, 4096, 128, 108)
    print(batch, units_by_head(*work), units_by_block(*work))
```

```text output
1 32 3
13 32 31
14 64 34
64 160 152
```

### Rules

- All numbers are whole and at least 1. Both results are whole numbers.
- A round that is only partly full lasts as long as a full one.

### Hints

<details>
<summary>Hint 1: rounds</summary>

How many rounds do 9 jobs need on 4 cores? It is the same calculation as for the blocks.

</details>

<details>
<summary>Hint 2: how long is a round?</summary>

In the first way, all jobs are equally long, so a round lasts as long as one job. How many units is that?

</details>

## Theory

### The same work, rounded at another place

With $J$ heads in total ($J$ = batch times heads), $T$ blocks for each and $C$ cores, the two times are

$$\left\lceil \frac{J}{C} \right\rceil \cdot T \qquad \text{and} \qquad \left\lceil \frac{J \cdot T}{C} \right\rceil$$

Both would be $J \cdot T / C$ without rounding. In the first, the rounding comes before the multiplication, and up to $T$ units are lost. In the second it comes last, and less than one unit is lost. Small jobs fill the cores better than large ones.

## Explanation

The jump in the example, from 32 to 64 units with one more sequence, is the sign of the first way. 13 sequences make 104 jobs, which fit into one round. 14 make 112, and four of them need a round of their own, in which 104 cores wait.

The authors of FlashAttention-2 give this as their second reason for the new version. A batch times heads of at least a hundred was common for short texts. For long ones, memory leaves room for only a few sequences, and exactly there attention is the largest part of the work.

Smaller jobs are not free. Each has to load all keys and values again, as [the count of the memory traffic](research-flash-hbm-bytes) shows, so one cannot make the blocks arbitrarily small. The same trade is made wherever work is handed out: in the pieces of a data loader, in the tasks of a build system, in the micro-batches of a pipeline.

## Afterwards

<details>
<summary>108 cores and 8 heads. Why was the first FlashAttention slow for one long text?</summary>

It gave each head to one core. 8 cores worked, and 100 had nothing to do.

</details>

<details>
<summary>Ten jobs of equal length on 4 cores. What share of the time do the cores work?</summary>

Three rounds with 12 places for 10 jobs, so $10 / 12 \approx 83\%$.

</details>

<details>
<summary>Why do many small jobs fill a machine better than a few large ones?</summary>

Only the last round can be partly empty, and with small jobs that round is short.

</details>
