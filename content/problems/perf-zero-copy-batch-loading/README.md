---
name: perf-zero-copy-batch-loading
title: Batches out of a file that is larger than the memory (memmap)
tags: [performance, data]
difficulty: Intermediate
---

## Statement

The text for training a language model is stored as one long row of numbers, one for each token. For ten billion tokens this is a file of 20 GB, more than many machines have memory. A step of the training needs almost nothing of it: a few dozen pieces of a thousand tokens each, from places that are drawn at random. So the file stays on the disk, and only these pieces are read.

The operating system offers a way to do this that looks like magic. A file can be *mapped*: it appears as an array, and the system reads a part of it only when somebody touches it. In NumPy this is `np.memmap(path, dtype=np.uint16, mode="r")`.

The file holds tokens as `uint16`, 2 bytes each, one after the other, and nothing else. Write two functions.

- `batch(path, starts, length)` takes $B$ places at which a piece begins, and returns the pair of the inputs and the answers, $(B, \text{length})$ each. Row $b$ of the inputs has the tokens from place `starts[b]` on. The answers are the same piece one token later.
- `random_starts(path, batch_size, length, rng)` draws so many places with `rng.integers`. Every place is allowed at which the piece and the token behind it still lie in the file, and all are equally likely.

### Example

A file with the tokens 0 to 19, so that each number says where it stands.

```python
import tempfile

path = tempfile.mkdtemp() + "/book.bin"
np.arange(20, dtype=np.uint16).tofile(path)
x, y = batch(path, np.array([0, 7, 16]), length=3)
print(x)
print(y)
starts = random_starts(path, 1000, 3, np.random.default_rng(0))
print(x.dtype, starts.min(), starts.max())
```

```text output
[[ 0  1  2]
 [ 7  8  9]
 [16 17 18]]
[[ 1  2  3]
 [ 8  9 10]
 [17 18 19]]
int64 0 16
```

### Rules

- Both results are `int64`, which is what PyTorch wants for an embedding.
- Only the pieces come into the memory, never the file. A test measures it, with a file of 100 MB.
- `random_starts` calls `rng.integers` once and returns what it gives. It does not read any tokens.
- The file has more than `length` tokens.

### Hints

<details>
<summary>Hint 1: all pieces at once</summary>

A table of places, one row for each piece, can be the index of an array. How do you get it from the starts and `np.arange`? `length + 1` tokens in each row are enough for both results.

</details>

<details>
<summary>Hint 2: the last place that is allowed</summary>

The piece needs `length` tokens and one more. With $n$ tokens in the file, at which place does the last such piece begin? `rng.integers(low, high)` never returns `high`.

</details>

<details>
<summary>Hint 3: how many tokens?</summary>

The size of the file says it: `Path(path).stat().st_size` is in bytes.

</details>

## Theory

### What mapping does

The processor translates every address of a program into a place in the real memory, in pages of 4 kB. For a mapped file, the pages are marked as "not there yet". When the program touches one, the processor stops, the operating system fetches the page from the disk, and the program goes on as if nothing had happened. If memory gets short, such pages are thrown away without being saved, because they are in the file anyway.

So the array can be larger than the memory. A batch of 32 pieces with 1,024 tokens each touches 64 kB of tokens, and with whole pages about twice as much.

### When is it slow?

If the file is read in small pieces from everywhere, each one is a request of its own to the disk. A disk with chips answers in a tenth of a millisecond, so this is fine. A disk that turns needs a hundred times as long. The system also keeps pages that were read. If the whole file fits into the free memory, it is all there after a while, and reading costs nothing any more.

## Explanation

Indexing a mapped array with a table of places copies exactly these tokens into a new array in the memory. `astype` turns them into `int64`, which is four times as large. That matters little for a batch, and it would matter a lot for the whole file.

A slice such as `tokens[a:b]` would copy nothing at all, and be read when it is used. That is good for one piece. For a batch they have to be copied anyway, to lie side by side.

The map is opened anew in each call. That is cheap, and it avoids a trap: in some versions of NumPy, an array that is kept for the whole training holds on to more and more pages, and it looks as if the program were losing memory.

Two bytes are enough as long as the vocabulary has no more than 65,536 tokens. GPT-2 has 50,257. For the larger ones of today one takes `uint32`.

## Afterwards

<details>
<summary>How can a program use a file that is larger than the memory like an array?</summary>

By mapping it. The operating system reads a page of the file only when it is touched, and can throw it away again if memory gets short.

</details>

<details>
<summary>A file has n tokens. How many places are there for a piece of T tokens together with its answers?</summary>

$n - T$. The piece needs $T$ tokens, and the last answer one more.

</details>
