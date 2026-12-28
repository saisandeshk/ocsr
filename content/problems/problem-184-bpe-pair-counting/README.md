---
name: problem-184-bpe-pair-counting
title: What one merge changes in the counts
tags: [language-models, tokenization]
difficulty: Intermediate
---

## Statement

Byte pair encoding [glues the most frequent pair together](seq-tokenization-bpe-single-merge), then needs the counts of all pairs again, thirty thousand times in a row. Counting the whole text anew each time takes days. But a merge changes little: only the pairs that touch a place where something was glued. Whoever corrects these few numbers never has to count again.

Write `merge_and_update(word, counts, pair)`. It glues `pair` together wherever it stands in `word`, from left to right, and corrects `counts`. It returns `(new_word, new_counts)`.

- `word` is a list of pieces, all of them strings. The glued piece is the two strings put together.
- `counts` is a dictionary from a pair of neighbors, a tuple, to the number of times that it appears. It holds the pairs of the **whole corpus**, of which `word` is only one word. So there may be pairs in it that `word` does not have.

`count_pairs(words)` in the starter counts a corpus from scratch. It shows what the numbers mean, and you can compare with it.

### Example

In `c a t s a t`, the pair `a t` stands twice. When both are glued together, four pairs go and three new ones come. The two pairs of the other word stay as they are.

```python
word = ["c", "a", "t", "s", "a", "t"]
counts = count_pairs([word, ["t", "e", "n"]])
new_word, new_counts = merge_and_update(word, counts, ("a", "t"))
show = lambda counts: "  ".join(f"{a}+{b} {n}" for (a, b), n in counts.items())
print(show(counts))
print(new_word)
print(show(new_counts))
```

```text output
c+a 1  a+t 2  t+s 1  s+a 1  t+e 1  e+n 1
['c', 'at', 's', 'at']
t+e 1  e+n 1  c+at 1  at+s 1  s+at 1
```

### Rules

- `new_counts` is what `count_pairs` would give for the corpus with the new word in it. A pair that no longer appears is not in it, not even with a 0. The order of the pairs does not matter.
- A piece can be glued only once: from `a a a`, the pair `("a", "a")` makes `aa a`.
- `count_pairs` counts every pair of neighbors, so `a a a` has the pair `("a", "a")` twice.
- If the pair does not stand in the word, both come back with the same content.
- `word` and `counts` themselves stay as they were.

### Hints

<details>
<summary>Hint 1: one place on paper</summary>

Write down `x a b y` and glue `a b`. Which three pairs were there before, and which two are there after?

</details>

<details>
<summary>Hint 2: at the edges</summary>

At the beginning of the word nothing stands on the left, and at the end nothing on the right. Which of the five pairs does not exist then?

</details>

<details>
<summary>Hint 3: two places side by side</summary>

In `a b a b`, the left neighbor of the second place is not `b` any more when you get there. It is the last piece of the new word that you are building. Take the left neighbor from there, and the case needs no code of its own.

</details>

## Theory

### Five numbers for each place

Glue $a\,b$ in $x\,a\,b\,y$ to the new piece $n$. Before, there were the pairs $(x, a)$, $(a, b)$ and $(b, y)$. After it, there are $(x, n)$ and $(n, y)$. Three counts go down by one and two go up. Everything else in the corpus stays.

### What that saves

Training makes $k$ merges on a text of $n$ pieces. Counting anew costs $k \cdot n$ steps. With corrections, a merge costs as many steps as there are places where it glues, and each place makes the text one piece shorter. The text cannot lose more than its $n$ pieces, so all corrections of the whole training together are at most $n$, whatever $k$ is.

To get there, one also has to find the places without a search, and the largest count without looking at all of them. Fast trainers keep a list of places for each pair, and the counts in a heap.

## Explanation

The left neighbor comes from `out`, the word that is being built, and the right one from the old word. With two places side by side, as in `a b a b`, the first one writes down the pair `(ab, a)`. When the second place is glued, exactly this pair is taken back, and `(ab, ab)` comes instead. So the counts are right at the end, although they were wrong for a moment. The same thing makes `a a a a` come out right.

The usual mistake is to take both neighbors from the old word. It passes every test with single places and leaves pairs in the counts that do not exist. A trainer with this mistake runs to the end without an error and learns other merges.

Real trainers keep each different word of the corpus once, together with how often it appears. They then add and subtract this number instead of 1.

## Afterwards

<details>
<summary>Which counts change when a pair is glued in one place?</summary>

The pair itself and the pairs with the left and the right neighbor go down by one. The two pairs of the new piece with its neighbors go up by one.

</details>

<details>
<summary>Why can a trainer for byte pair encoding avoid counting the whole text after each merge?</summary>

A merge changes only pairs that touch a glued place. Each glued place makes the text one piece shorter, so there are at most as many corrections in the whole training as the text has pieces.

</details>
