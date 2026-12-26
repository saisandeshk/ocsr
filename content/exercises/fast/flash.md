# Attention without the matrix

**Platform** — Python 3 with NumPy

## Description

Attention compares every word with every other one. For 5,000 words that makes 25 million scores, and none of them is wanted: what counts is one row of the answer for each word. FlashAttention never writes the scores down. It computes them tile by tile, uses each tile at once, and forgets it. Write that kernel.

`flash.py` has a GPU in it, a page long. A launch runs your kernel once for each tile of queries, and such a run is a program. It cannot reach into the large memory. It can `load` rows into its own, fast one, and `store` rows from there. The GPU counts what is moved, and it measures how much a program holds at once: more than 512 KiB, and it stops.

The kernel in the file is right. It loads all the keys and values, and so it works for 300 words and not for 1,000. Yours keeps its tile of queries and lets the keys and values come by in tiles.

## Example

This is the finished kernel. However long the text is, a program holds the same:

```console
$ python3 flash.py
  100 words:    0.1 MB loaded,  0.0 MB stored, never more than 136 KiB held
  300 words:    0.6 MB loaded,  0.1 MB stored, never more than 136 KiB held
 1000 words:    4.7 MB loaded,  0.3 MB stored, never more than 136 KiB held
 5000 words:  104.8 MB loaded,  1.3 MB stored, never more than 136 KiB held
```

**Try first** — Take a tile of 64 queries, and 64 keys and 64 values of 64 numbers each. How many bytes are they, and how many is the tile of scores? Then draw the matrix of scores for a text of 150 words, cut it into tiles of 64, and colour what a causal kernel may leave out. Which tiles need a mask, and which rows and columns are no words at all?

**Go on** — Each program loads the same keys again. Launch it with a tile of 32 and of 128, and compare the megabytes loaded with the kibibytes held: which one do you pay for the other with? Then store one more number for each query, the largest score plus the logarithm of the sum, and work out from it, from one row of `q` and all of `k`, a single row of the matrix. That is how the backward pass gets its probabilities back.

## Concepts to learn

1. **What was added up can be measured again** <!-- use online-softmax -->

   A softmax takes the largest score of its row away before it computes an exponential, because otherwise the numbers grow too large. You do not know the largest score before the last tile. So you use the largest so far, and when a larger one comes by, one factor puts everything right that is in the sum already: `exp(old - new)`. The sum of the values needs the same factor.\
   **Also** — [FlashAttention](https://arxiv.org/abs/2205.14135) and [FlashAttention-2](https://arxiv.org/abs/2307.08691), whose loops go the way of yours

   <details><summary>Review questions</summary>
   <details><summary>The largest so far is 2 and the sum is 1.5. A tile comes by with one single score, 3. What are the two afterwards?</summary>3, and 1.5 · exp(-1) + 1, about 1.55.</details>
   <details><summary>Why does a program begin with minus infinity as its largest score?</summary>Then the first factor is exp(-∞), which is 0, and the empty sum counts for nothing. With 0 instead, scores far below zero would all become 0, and the sum with them.</details>
   <details><summary>When is the answer divided by the sum?</summary>Once, after the last tile. Before that the sum is not complete.</details>
   </details>

2. **A tile that hangs over the edge** <!-- use tail-masks -->

   A kernel is made for tiles of one size, and few texts are a multiple of it. So the last tile reaches behind the end, and `load` fills it up with zeros, as Triton does when you ask for it. A key of zeros has the score 0 with everybody. That is no small score, it is one like any other, and it takes a share of the softmax unless you put it at minus infinity.

   <details><summary>Review questions</summary>
   <details><summary>Rows of queries behind the end are computed as well. Why does that do no harm?</summary>Each row has a softmax of its own, and <code>store</code> leaves out rows that <code>out</code> does not have.</details>
   <p><strong>Common misconception</strong> “A row of zeros adds nothing.” It adds nothing to the values. To the sum it adds exp(0), before the largest is taken away.</p>
   </details>

3. **Half of the tiles need not be loaded** <!-- use causal-block-skipping -->

   A word that may only look back has nothing to do with tiles that begin behind it. For them a kernel ends its loop earlier. That is worth more than a mask, which hides scores after they have been paid for. Only tiles on the diagonal need one.

   <details><summary>Review questions</summary>
   <details><summary>Of 100 by 100 tiles, how many are computed?</summary>5,050: one for the first program, 100 for the last.</details>
   <details><summary>Why do large kernels launch the programs from the last to the first?</summary>The last ones have the most to do. If they began at the end, all others would be finished and wait for them.</details>
   </details>

4. **Fast memory is what the tile has to fit in** <!-- use tiling-for-scratchpads -->

   A cache decides by itself what it keeps. The shared memory of a GPU holds what the program has put there, and there is room for so and so many bytes and not for one more. So the size of a tile is worked out before the kernel is written. A larger tile of queries means that each key, once loaded, is used by more of them.\
   **Also** — [Triton · Matrix multiplication](https://triton-lang.org/main/getting-started/tutorials/03-matrix-multiplication.html)

   <details><summary>Review questions</summary>
   <details><summary>With tiles of 128 queries instead of 64, how often is each key loaded?</summary>Half as often, because there are half as many programs.</details>
   </details>
