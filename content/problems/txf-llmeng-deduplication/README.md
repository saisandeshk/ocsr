---
name: txf-llmeng-deduplication
title: Nearly the same page
tags: [data, hashing, algorithms]
difficulty: Advanced
---

## Statement

The same article stands on hundreds of web pages, each time with another date, another menu and one word changed. A model that reads it a hundred times learns it by heart. So doubles have to go, also those that are only *nearly* the same. But comparing each of a billion pages with each other one takes $10^{18}$ comparisons. There is a trick that needs a few hundred steps for each page, and it is one of the finest uses of chance.

A page is seen as the set of its *shingles*, all pieces of $n$ words in a row. Two pages are alike if they have many of them in common. The *Jaccard similarity* is the number of common shingles divided by the number of all shingles in either page.

Now take a random function that gives every shingle a number, and note for each page only the *smallest* number that occurs. For two pages, these smallest numbers are the same with a probability that equals their similarity. With 128 such functions, a page becomes 128 numbers, its *signature*, and the share of equal places estimates the similarity.

- `shingles(text, n)` returns the set of all pieces of $n$ words, as tuples. A text with fewer words has one single shingle with all of its words, and an empty one has none.
- `signature(pieces, seeds)` returns the smallest number for each seed, as a list. `number(piece, seed)` is there for you and gives the number for a shingle.
- `candidates(signatures, bands)` finds the pairs that are worth a closer look, without comparing all of them. Each signature is cut into `bands` pieces of equal length. Two pages are a pair if they agree in *all* numbers of at least one piece. Return a set of pairs `(i, j)` with $i < j$.

### Example

A sentence, nearly the same sentence, and another one.

```python
texts = [
    "the storm reached the coast on monday and left many houses without power",
    "the storm reached the coast on tuesday and left many houses without power",
    "a new library was opened in the old station on the other side of the river",
]
sets = [shingles(text, 2) for text in texts]
marks = [signature(pieces, range(128)) for pieces in sets]
for i, j in ((0, 1), (0, 2)):
    real = len(sets[i] & sets[j]) / len(sets[i] | sets[j])
    guess = sum(a == b for a, b in zip(marks[i], marks[j])) / 128
    print(f"{i} and {j}: real {real:.2f}, from the signatures {guess:.2f}")
print(candidates(marks, bands=32))
```

```text output
0 and 1: real 0.71, from the signatures 0.66
0 and 2: real 0.00, from the signatures 0.00
{(0, 1)}
```

### Rules

- The length of the signatures is a multiple of `bands`.
- `candidates` must not compare all pairs. A test has 20,000 pages.
- Every text in the tests of `signature` has at least one shingle.

### Hints

<details>
<summary>Hint 1: pages in drawers</summary>

Take one band. Put every page into a drawer that carries the numbers of this band as its name. Which pages are pairs then? In Python, a drawer is an entry of a dict.

</details>

<details>
<summary>Hint 2: bands are not mixed</summary>

Numbers from different bands must not meet in one drawer. Use a new dict for each band.

</details>

## Theory

### Why the smallest number tells the similarity

A random function puts all shingles of both pages into a random order. Which one comes first? Each of them with the same chance. If it is one that both pages have, it is the first of both, and the smallest numbers are equal. If it is one that only one page has, they are not. So they are equal with the probability

$$\frac{\text{common shingles}}{\text{all shingles}}$$

which is the Jaccard similarity.

### How bands find the pairs

With $r$ numbers in a band, two pages with the similarity $s$ agree in a whole band with $s^r$. With $b$ bands, they become a pair with the probability

$$1 - (1 - s^r)^b$$

For 32 bands of 4 numbers, that is 100 % for a similarity of 0.8, 87 % for 0.5, and 5 % for 0.2. The curve is flat, then steep, then flat again. With the number of bands, one chooses where the step is.

### What it costs

Every page is put into $b$ drawers. The work grows with the number of pages and not with its square. Only pages in the same drawer are ever compared.

## Explanation

The pairs are *candidates*. For each, one can compute the real similarity and drop those that are not close enough. From the pairs that are left, one builds groups, for example with [union-find](sheet-union-find-operations), and keeps one page of each.

Python's own `hash` gives other numbers for texts in every run of the program. For a signature that is stored and compared later, that would be a disaster. So the function given here uses a real hash with the seed in it.

Doubles hurt twice. The model learns them by heart and repeats them word for word, and pages that stand in the training *and* in the test make the results look better than they are. Without doubles, a model reaches the same quality with less text.

## Afterwards

<details>
<summary>How can one estimate how similar two pages are from a few numbers for each?</summary>

A random function numbers all pieces of text, and each page keeps the smallest number. For two pages, it is the same with a probability equal to their Jaccard similarity. Many such functions give a good estimate.

</details>

<details>
<summary>How does one find similar pages among a billion without comparing all pairs?</summary>

The signature of each page is cut into bands, and the page is put into a drawer for each band. Only pages that meet in a drawer are compared.

</details>
