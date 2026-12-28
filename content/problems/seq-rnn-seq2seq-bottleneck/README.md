---
name: seq-rnn-seq2seq-bottleneck
title: How many words fit into one vector? (the seq2seq bottleneck)
tags: [recurrent-networks, translation, attention]
difficulty: Intermediate
---

## Statement

The first neural translators read a sentence to its end and kept a single vector, the last [memory](seq-rnn-cell-forward) of the network. From this vector alone, a second network wrote the translation. For short sentences this worked amazingly well. For long ones it fell apart, and the search for the reason led to attention.

How much can such a vector hold? Take the best case: a network that forgets nothing. Its memory $h$ has $D$ numbers and starts at 0. At each word $w$ it is turned by a fixed rotation $R$, and the vector of the word, row $w$ of a table $E$, is added:

$$h \leftarrow R\,h + e_w$$

- `encode(words, E, R)` returns the memory after the last word, $(D,)$. `words` holds $S$ word numbers, `E` is $(V, D)$, and `R` is $(D, D)$.
- `decode(h, length, E, R)` reads the words out again, the last one first. In each round, the word whose vector has the largest dot product with $h$ is taken for the last one. Then the round undoes its step: take the vector of this word out of $h$, and turn back by $R^\top$. Return the `length` words in the order of the sentence, as a list of `int`.

### Example

Sentences of random words from a vocabulary of 1,000. Which share of the words comes back right, for longer and longer sentences and three sizes of the memory?

```python
def right(D, S, tries=40):
    rng = np.random.default_rng(0)
    E = rng.normal(size=(1000, D))
    E /= np.linalg.norm(E, axis=1, keepdims=True)
    R = np.linalg.qr(rng.normal(size=(D, D)))[0]
    hits = 0
    for _ in range(tries):
        words = rng.integers(1000, size=S)
        hits += np.mean(decode(encode(words, E, R), S, E, R) == words)
    return hits / tries

lengths = (5, 10, 20, 40)
print("words   ", *(f"{S:5}" for S in lengths))
for D in (128, 256, 512):
    print(f"D = {D:3} ", *(f"{right(D, S):5.0%}" for S in lengths))
```

```text output
words        5    10    20    40
D = 128   100%   76%   13%    3%
D = 256   100%  100%   75%   12%
D = 512   100%  100%   99%   68%
```

### Rules

- The rows of `E` have the length 1, and $R$ is a rotation, so $R^\top R = I$.
- If two words have the same largest dot product, the smaller number wins.
- An empty sentence gives a memory of zeros, and `length=0` an empty list.
- Nothing that is passed in gets changed.

### Hints

<details>
<summary>Hint 1: what is in the memory?</summary>

Write down $h$ after three words. Which of the three vectors has not been turned at all?

</details>

<details>
<summary>Hint 2: one round of reading</summary>

If the word was guessed right, then after taking it out and turning back, $h$ is exactly the memory from before this word. The next round looks like the first.

</details>

## Theory

### Why it breaks down

After $S$ words, the memory is a sum of $S$ vectors, each turned a different number of times:

$$h = e_{w_S} + R\, e_{w_{S-1}} + R^2 e_{w_{S-2}} + \dots$$

The dot product with the right last word gives 1, plus the dot products with $S - 1$ turned vectors. In $D$ dimensions, two random directions have a dot product of about $\pm 1 / \sqrt D$. So the noise is about $\sqrt{S / D}$.

The wrong words have only the noise, but there are 999 of them, and the luckiest gets more than three times its usual size. The right word wins as long as the noise is below about a quarter. That gives

$$\sqrt{S / D} < \tfrac14 \quad\Longleftrightarrow\quad S < D / 16$$

The table agrees: 256 numbers hold about 16 words. Twice as many words need a vector twice as long.

### One mistake, and all is lost

If a word is read wrongly, the wrong vector is taken out, and the noise grows for all words before it. This is why the shares fall so steeply behind the border.

## Explanation

A trained network does better than this one, because it knows that sentences are not random words. It keeps the meaning, and not every word needs its own numbers. The first translator of this kind had a memory of 8,000 numbers. But the vector has the same size for five words and for fifty, and sooner or later it is too small.

One way out is a larger vector. The better one: do not throw the other memories away. Each word leaves one behind when it is read. If the writer may look at all of them, there is as much room as the sentence has words. For this, it has to choose where to look. That is [attention](research-bahdanau-attention-weights).

A cheaper trick makes the first words easier to reach: [read the sentence backwards](research-seq2seq-reverse-source).

The bottleneck has not left us. A vector for a whole paragraph, as in a search engine, is one too. It is good at saying what a text is about, and bad at saying what exactly stands in it.

## Afterwards

<details>
<summary>What is the bottleneck of a seq2seq model without attention?</summary>

Everything that the writer knows about the sentence has to fit into one vector of fixed size, however long the sentence is.

</details>

<details>
<summary>How does the number of words that a vector can hold grow with its length?</summary>

In proportion. In this experiment it takes about 16 numbers for each word.

</details>

<details>
<summary>How does attention get around the bottleneck?</summary>

All memories of the reader are kept, one for each word, and the writer chooses at each step which of them to look at.

</details>
