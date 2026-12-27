---
name: agentic-overlapping-chunking
title: "Cut a text into pieces, and join what was found"
tags: [agents, retrieval, tokens]
difficulty: Beginner
---

## Statement

To search in a long document, you cut it into chunks, and each one gets an embedding of its own. A cut can go through the middle of a sentence, so neighbors overlap: the last `overlap` tokens of one chunk are the first ones of the next. Whatever is shorter than the overlap is then whole in at least one chunk.

The overlap has a price when the results go into a prompt. If the search finds chunks 3 and 4, their common tokens would be there twice, so neighbors have to be joined again.

```text
size 5, overlap 2

tokens   0  1  2  3  4  5  6  7  8  9 10
chunk 0  ─────────────
chunk 1           ─────────────
chunk 2                    ─────────────
```

- `chunk_tokens(tokens, size, overlap)` returns the list of chunks. Each one is a list of `size` tokens, only the last one may be shorter.
- `join_hits(tokens, hits, size, overlap)` takes the numbers of the chunks that a search has found, in any order. It returns the passages that they cover, in the order of the text. Chunks that overlap or touch become one passage.

### Example

The date is in chunk 1, the reason in chunk 2. Joined, they read like the original.

```python
words = "The launch was moved from Monday to Friday because of wind".split()
for chunk in chunk_tokens(words, size=5, overlap=2):
    print(" ".join(chunk))
print([" ".join(p) for p in join_hits(words, [2, 1], size=5, overlap=2)])
```

```text output
The launch was moved from
moved from Monday to Friday
to Friday because of wind
['moved from Monday to Friday because of wind']
```

### Rules

- The first chunk that reaches the end of the text is the last one. There is no chunk that consists only of tokens from the one before.
- An empty text has no chunks.
- An overlap that is not smaller than the size is a `ValueError` in `chunk_tokens`: the cuts would never move forward.
- A chunk that was found twice counts once. `tokens` and `hits` stay as they were.

### Hints

<details>
<summary>Hint 1: from start to start</summary>

Each chunk has `size` tokens, and shares `overlap` of them with the one before. How far is it from one start to the next?

</details>

<details>
<summary>Hint 2: where the last chunk starts</summary>

A chunk is needed only if the one before it has not reached the end. What does this say about its start, compared with `len(tokens) - overlap`?

</details>

<details>
<summary>Hint 3: joining is about places</summary>

Do not compare tokens: words repeat in a text. Work with starts and ends. If the hits are sorted, when does the next one continue the last passage?

</details>

## Explanation

The distance between two starts is `size - overlap`. The common mistake is the end of the loop. If the starts run up to `len(tokens)`, the last chunk can lie completely inside the one before it. It says nothing new, and it is short, so it often gets a high score in the search. The solution avoids it with the bound `len(tokens) - overlap`.

`join_hits` is the merging of intervals. After sorting, a hit either begins inside or at the end of the last passage and extends it, or it opens a new one. It uses positions and never looks at the words. A version that compares the end of one chunk with the start of the next is wrong as soon as a text repeats itself.

Usual sizes are a few hundred tokens, with an overlap of 10 to 20 percent. A larger chunk has more context and a blurrier embedding, since one vector stands for all of it. Good splitters try to cut at headings, paragraphs and sentences first, and count tokens only within those. `RecursiveCharacterTextSplitter` in LangChain works this way.

## Afterwards

<details>
<summary>What is the overlap of chunks for?</summary>

A sentence that is cut in one chunk is whole in its neighbor, as long as it is not longer than the overlap.

</details>

<details>
<summary>Where do the chunks of a text with n tokens start?</summary>

At multiples of `size - overlap`, as long as the start is below `n - overlap`. After that, everything is covered.

</details>

<details>
<summary>What must be done with found chunks before they go into a prompt?</summary>

Neighbors are joined by their positions, or the overlap would be there twice.

</details>
