---
name: search-bm25
title: A rare word says more, and the tenth time says little (BM25)
tags: [databases, search, information-retrieval]
difficulty: Intermediate
---

## Statement

Somebody types three words into the search field of a shop. A thousand texts contain at least one of them. Which ones belong on the first page? To count the hits is a bad answer: long texts win, and so does the word "the". The formula that nearly all search engines begin with is called BM25. It is from the nineties, has no learned part, and is still hard to beat.

To be quick, the engine does not look through the texts at all. It uses an *inverted index*. For each word it holds the texts in which the word occurs, and how often. A search only touches the lists of its own words.

Let $N$ be the number of texts and $n_w$ the number of those that contain the word $w$. In a text $d$, the word occurs $f$ times, the text has $\ell_d$ words, and $\bar\ell$ is the mean length of all texts. Then

$$
\text{score}(d) = \sum_{w \text{ in the query}} \underbrace{\ln\left(1 + \frac{N - n_w + 0.5}{n_w + 0.5}\right)}_{\text{how rare?}} \cdot \underbrace{\frac{f \cdot (k + 1)}{f + k \cdot (1 - b + b \cdot \ell_d / \bar\ell)}}_{\text{how often?}}
$$

with $k = 1.2$ and $b = 0.75$. Write a class `Search`.

- `Search(texts, k=1.2, b=0.75)` builds the index of a list of texts. The number of a text is its place in the list. `postings` is a dictionary: `postings[word][number]` says how often the word is in this text.
- `best(query, count=10)` returns the best texts as a list of pairs `(number, score)`, the best one first.

`words(text)` is given and makes a list of words in small letters.

### Example

```python
texts = [
    "the cat sat on the mat",
    "the cat, the cat, the cat, the cat and the cat again",
    "the dog and the cat play in the garden of the old house by the river",
    "the dog sleeps",
    "a zebra in the garden",
]
search = Search(texts)
print(search.postings["cat"])
for query in ("the cat", "cat zebra", "dog", "whale"):
    print(query, [(n, round(s, 2)) for n, s in search.best(query, 3)])
```

```text output
{0: 1, 1: 5, 2: 1}
the cat [(1, 1.05), (0, 0.74), (2, 0.53)]
cat zebra [(4, 1.66), (1, 0.9), (0, 0.61)]
dog [(3, 1.19), (2, 0.64)]
whale []
```

In the second search, one zebra counts more than five cats. In the third one, the short text about the dog is in front of the long one.

### Rules

- Only texts with at least one word of the query are in the result, at most `count`. With equal scores, the smaller number comes first.
- A word that is in no text adds nothing. A word that is twice in the query counts twice.
- A search takes only as long as the lists of its words are. The last test asks 3,000 questions about rare words in 4,000 texts.
- A text may be empty. There is at least one text that is not.

### Hints

<details>
<summary>Hint 1: building the lists</summary>

`Counter(words(text))` says how often each word is in one text. Turn that around: go through its items and write each one under its word.

</details>

<details>
<summary>Hint 2: which loop is outside?</summary>

Do not go through the texts and ask for each word. Go through the words of the query and add something to every text in the list of that word. A `defaultdict(float)` collects the sums.

</details>

## Theory

### How often: a curve that gets flat

Without the length, the second factor is $\frac{f (k+1)}{f + k}$. For $f = 1$ it is exactly 1. For large $f$ it approaches $k + 1 = 2.2$. So the tenth cat adds hardly anything to the ninth, and no text can win by repeating a single word.

The length changes how quickly the curve rises. In a text of mean length, the bracket is 1. In one that is twice as long, it is 1.75, and the same number of hits counts less: in a long text a word may occur by chance. With $b = 0$ the length would not matter, and with $b = 1$ it would matter fully.

### How rare: evidence

A word that is in every text says nothing about any of them. Its first factor is $\ln(1 + \frac{0.5}{N + 0.5})$, nearly 0. That is why nobody has to remove "the" from the query. A word that is in one of a million texts has a factor of about 13.

## Explanation

The two parts do different work. The first compares the *words* of a query with each other and is the same for all texts. The second compares the *texts*. If you search for a single word, the first part changes nothing in the order.

A common mistake is to divide by the wrong length: the number of *different* words, or the number of letters. The formula needs the number of words with all repetitions, and the mean of it. Another one is to go through all texts for each search. This gives the same answers and gets slower with each new text.

Lucene, on which Elasticsearch and OpenSearch are built, uses this formula by default, and has left out the constant factor $k + 1$ since its version 8, because it does not change the order. Its lists are sorted by the number of the text and stored in blocks, each with the best score that is possible in it. So whole blocks can be skipped if they can no longer reach the first page.

BM25 only knows words. A search for "sofa" does not find "couch". Search by meaning, with vectors, does, and in turn it misses rare names and part numbers. So the two are often used together.

## Afterwards

<details>
<summary>What is an inverted index?</summary>

A dictionary from each word to the list of texts in which it occurs, often with the number of times. A search reads only the lists of its own words.

</details>

<details>
<summary>Which three ideas are in BM25?</summary>

Rare words count more. Repeating a word helps less and less. In a long text, a hit counts less than in a short one.

</details>

<details>
<summary>Why does BM25 need no list of words such as "the" that are to be left out?</summary>

Such a word is in nearly every text, so its weight is close to 0.

</details>
