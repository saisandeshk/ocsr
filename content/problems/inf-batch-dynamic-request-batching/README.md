---
name: inf-batch-dynamic-request-batching
title: A batch without much padding
tags: [serving, batching]
difficulty: Intermediate
---

## Statement

A model takes a batch of texts as one table: a row for each text, all rows of the same length. Short texts are filled up with padding, and the padding costs as much time as real words. A text with 500 tokens beside three with 10 makes a table of 2,000 places, and 1,470 of them are empty.

So one puts texts of similar length together, and limits a batch by the size of its *table* and not by the number of texts. Write

- `make_batches(lengths, most)`: `lengths` holds the number of tokens of each text. Go through the texts from the shortest to the longest, and put each into the present batch as long as the table, number of rows times longest row, has at most `most` places. Otherwise begin a new batch. Return the batches as lists of positions in `lengths`.
- `padding_share(lengths, batches)`: which share of all places of all tables is padding, from 0 to 1.

### Example

The same six texts, first in the order in which they came, and then sorted.

```python
lengths = [500, 10, 480, 12, 11, 460]
as_they_came = [[0, 1], [2, 3], [4, 5]]
sorted_ones = make_batches(lengths, most=1000)
print(sorted_ones)
print(round(padding_share(lengths, as_they_came), 3))
print(round(padding_share(lengths, sorted_ones), 3))
```

```text output
[[1, 4, 3], [5, 2], [0]]
0.489
0.015
```

### Rules

- Texts of the same length keep their order.
- A single text that is longer than `most` gets a batch of its own. No text is ever left out.
- All lengths are at least 1. Without any texts, there are no batches, and the share is 0.0.

### Hints

<details>
<summary>Hint 1: how large would the table be?</summary>

In sorted order, the text that comes in last is the longest one. So the table with it has the size "rows so far plus one" times "its length".

</details>

<details>
<summary>Hint 2: positions, not lengths</summary>

`sorted(range(len(lengths)), key=...)` sorts the positions. Python's sorting keeps the order of equal ones.

</details>

## Theory

### Why the size of the table is the right limit

Time and memory of a pass grow with the number of places in the table. A fixed number of texts is a bad limit in both directions: 32 long texts may not fit into the memory, and 32 short ones leave the card nearly idle. With a limit for the places, a batch holds many short texts or a few long ones, and every pass takes about the same time.

### Sorted, and how far

For a large job that runs over night, sort everything. For training, a fixed order from short to long is harmful: the model would see all short texts first. There one shuffles, cuts the data into large pools of some thousand texts, and sorts only inside of each pool.

For live requests, one sorts whoever is waiting at the moment. Then a long text must not wait forever behind the short ones, so its waiting time has to count as well.

## Explanation

One pass over the sorted positions is enough, because each batch only needs to know how many texts it has. The new text is always the longest one so far.

The other way out is to have no padding at all. In training, texts are cut and [joined end to end](txf-llmeng-sequence-packing). In serving, tables with rows of different lengths are replaced by one long row, with a mask that keeps the texts apart.

The answers come out in another order than the texts came in. The positions tell where each one belongs. Forgetting to sort them back is a frequent mistake, and all answers are then right and belong to the wrong questions.

## Afterwards

<details>
<summary>What does it cost to put a long text into a batch of short ones?</summary>

All rows are filled up to the length of the longest one. The padding takes as much time and memory as real tokens.

</details>

<details>
<summary>Why limit a batch by the number of places in its table and not by the number of texts?</summary>

Time and memory depend on the places. So each batch costs about the same, with many short texts or a few long ones.

</details>
