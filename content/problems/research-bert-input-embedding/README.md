---
name: research-bert-input-embedding
title: Two sentences in one row (BERT's input)
tags: [transformers, embeddings, text]
difficulty: Intermediate
---

## Statement

"Does the second text answer the first?" "Do both say the same?" Many questions are about *two* texts, and a transformer reads one row of tokens. BERT puts both into this row, with marks between them, and tells each token to which text it belongs. The answer is read at the first mark, which has no meaning of its own and can look at everything.

```text
token      [CLS]  is  it  raining  [SEP]  yes  a  lot  [SEP]  [PAD]
segment      0    0   0      0       0     1   1   1     1      0
position     0    1   2      3       4     5   6   7     8      9
real         1    1   1      1       1     1   1   1     1      0
```

- `bert_batch(pairs, max_len, cls, sep, pad)` makes the rows. `pairs` is a list of $N$ pairs `(a, b)`, each a list of token numbers. For a single text, `b` is `None`: the row is then `[CLS] a [SEP]`, all in segment 0. It returns three arrays of whole numbers, each $(N, T)$, where $T$ is the length of the longest row: the tokens, the segments, and the *mask* with 1 for real tokens and 0 for filler. The filler stands at the end and has the segment 0.
- If a row would be longer than `max_len`, shorten the texts: take away the *last* token of the longer text, again and again, until it fits. If both are equally long, take it from `b`. The marks always stay.
- `bert_input_embedding(token_ids, segment_ids, tok_table, seg_table, pos_table)` gives each token its vector, the sum of three: that of the token, that of its segment and that of its position. The tables are $(V, d)$, $(2, d)$ and $(\text{max\_len}, d)$. The ids are $(T,)$ or $(N, T)$, and the result has one more axis, $d$.

### Example

The second pair is too long for 10 tokens. Its first text loses most, since it is the longer one.

```python
pairs = [([7, 8, 9], [5, 6]), (list(range(20, 30)), [40, 41, 42]), ([7], None)]
tokens, segments, mask = bert_batch(pairs, max_len=10, cls=1, sep=2, pad=0)
print(tokens)
print(segments)
print(mask.sum(axis=1))
tables = np.eye(50), 100 * np.eye(2, 50), 1000 * np.eye(10, 50)
x = bert_input_embedding(tokens, segments, *tables)
print(x.shape, x[0, 5, :8])
```

```text output
[[ 1  7  8  9  2  5  6  2  0  0]
 [ 1 20 21 22 23  2 40 41 42  2]
 [ 1  7  2  0  0  0  0  0  0  0]]
[[0 0 0 0 0 1 1 1 0 0]
 [0 0 0 0 0 0 1 1 1 1]
 [0 0 0 0 0 0 0 0 0 0]]
[ 8 10  3]
(3, 10, 50) [   0.  100.    0.    0.    0. 1001.    0.    0.]
```

The last line is token 5 in segment 1 at position 5. All three are in the sum.

### Rules

- `max_len` leaves room for the marks and at least one token of each text. Every text has at least one token.
- The rows are only as long as the longest one needs, and not always `max_len`.
- `pairs` and its lists stay as they are.

### Hints

<details>
<summary>Hint 1: which length counts</summary>

How many marks does a row with two texts have, and how many one with a single text? What is left of `max_len` is what the texts may have together.

</details>

<details>
<summary>Hint 2: one row first</summary>

Write a function for a single pair that returns its tokens and its segments as lists. After that, only the filler is missing.

</details>

<details>
<summary>Hint 3: the table of positions</summary>

The positions are the same for every row, 0 to $T - 1$. The first $T$ rows of the table are $(T, d)$, and NumPy adds them to $(N, T, d)$.

</details>

## Theory

### Why cut the longer text?

Suppose a question has 12 tokens and the text with the answer 700, and there is room for 509. If one cut at the end of the row, the question would survive in one order of the two and vanish in the other. If both lost the same number, nothing would be left of the question. Always shortening the longer one keeps short texts whole.

### What the segment is good for

A token is the same vector in both texts. Position 5 can belong to the first or to the second one. The mark `[SEP]` says where the border is, but every token would have to look for it first. The segment says it at once, at every place. For a question such as "do both contain the same name?" this is what matters.

## Explanation

Real tokenizers do both steps in one call, `tokenizer(a, b, truncation="longest_first", padding=True)`. The third array goes to the attention as [its mask](lm-padding-attention-mask). If it is forgotten, every token looks at the filler, and the result for a text depends on what else is in the batch.

The table of positions has 512 rows, and this is why BERT cannot read longer texts. The three vectors are added, as in every [transformer with learned positions](seq-embeddings-combine-token-positional). After the sum, BERT has a layer norm and dropout, left out here.

Later models gave the segments up. RoBERTa has none, and only sets marks. In a language model for conversations, special tokens [say who is speaking](lm-special-tokens-chat-template), and the position is [turned into the attention](seq-embeddings-rope).

## Afterwards

<details>
<summary>How does BERT take in two texts at once?</summary>

In one row: `[CLS]`, the first text, `[SEP]`, the second text, `[SEP]`. Each token also gets a vector that says to which of the texts it belongs.

</details>

<details>
<summary>Which three vectors are added up for each token of BERT's input?</summary>

Those of the token, of its segment and of its position.

</details>

<details>
<summary>Two texts are too long together. Which one is shortened, and why?</summary>

Always the longer one, token by token. A short question then stays whole beside a long text.

</details>
