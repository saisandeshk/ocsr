---
name: lda-topic-conditional
title: Which bank is meant? Topics from counting alone (LDA)
tags: [text, probability, sampling]
difficulty: Advanced
---

## Statement

Eight short texts, some about rivers and some about money. Nobody says so, and the word "bank" occurs in both. *Latent Dirichlet allocation* (LDA) finds out. It supposes that each word of each text belongs to one of $K$ hidden topics. A text prefers a few topics, and a topic prefers certain words.

*Gibbs sampling* finds the topics. Give every word a random topic. Then go through all words again and again. Take one word out, look at the topics of all *others*, and draw a new topic for it. Topic $k$ is likely if it is frequent in this text, and if this word is frequent in it:

$$P(k) \;\propto\; (n_{dk} + \alpha) \cdot \frac{m_{kw} + \beta}{m_k + V\beta}$$

$n_{dk}$ is the number of words of text $d$ in topic $k$, $m_{kw}$ how often the word $w$ has the topic $k$ in all texts, and $m_k$ how many words have the topic $k$ at all. $V$ is the size of the vocabulary, and $\alpha$ and $\beta$ are small numbers above 0.

All words stand in one long list: `docs`, `words` and `topics` are $(T,)$ and hold the text, the word and the topic of each place.

- `topic_conditional(text_counts, word_counts, totals, alpha, beta, V)` returns $P(k)$ for one place, $(K,)$, adding up to 1. The three arrays are $(K,)$: $n_{dk}$, $m_{kw}$ and $m_k$ for the text and the word of this place, without the place itself.
- `sweep(docs, words, topics, K, V, alpha, beta, rng)` goes once through all places in their order, draws a new topic for each with `rng.choice(K, p=...)`, and returns the new list of topics. Each draw already sees the new topics of the places before it.
- `estimates(docs, words, topics, K, V, alpha, beta)` returns the pair `(theta, phi)`: the shares of the topics in each text, $(D, K)$, and the shares of the words in each topic, $(K, V)$:

$$\theta_{dk} = \frac{n_{dk} + \alpha}{n_d + K\alpha}, \qquad \phi_{kw} = \frac{m_{kw} + \beta}{m_k + V\beta}$$

### Example

After 200 sweeps, each text has its topic, and each topic its words. The last line shows for every "bank" the number of its text and the topic that it was given. "Bank" has two meanings, and the texts decide.

```python
texts = [
    "river water bank fish", "bank loan money", "fish water river river",
    "money loan bank interest", "water bank fish river", "interest money loan",
    "river fish water", "loan bank interest money",
]
names = sorted({w for t in texts for w in t.split()})
places = [(d, names.index(w)) for d, t in enumerate(texts) for w in t.split()]
docs, words = np.array(places).T
rng = np.random.default_rng(1)
topics = rng.integers(0, 2, size=len(docs))
for _ in range(200):
    topics = sweep(docs, words, topics, 2, len(names), 0.1, 0.1, rng)
theta, phi = estimates(docs, words, topics, 2, len(names), 0.1, 0.1)
print(theta.argmax(axis=1))
for row in phi:
    print({names[w]: round(float(row[w]), 2) for w in np.argsort(-row)[:4]})
bank = words == names.index("bank")
print(np.column_stack([docs[bank], topics[bank]]).tolist())
```

```text output
[1 0 1 0 1 0 1 0]
{'loan': 0.28, 'money': 0.28, 'interest': 0.21, 'bank': 0.21}
{'river': 0.32, 'fish': 0.26, 'water': 0.26, 'bank': 0.13}
[[0, 1], [1, 0], [3, 0], [4, 1], [7, 0]]
```

### Rules

- The number of texts $D$ is the largest entry of `docs` plus 1. A topic can be empty.
- `sweep` changes none of the arrays that it gets, and takes all randomness from `rng`.
- The counts must be right after each single draw. They need not be counted anew each time.

### Hints

<details>
<summary>Hint 1: three tables that move along</summary>

At the start of a sweep, count $n$, $(D, K)$, $m$, $(K, V)$, and the totals. For each place, subtract 1 at its old topic in all three, draw, and add 1 at the new topic.

</details>

<details>
<summary>Hint 2: counting pairs</summary>

`np.add.at(table, (docs, topics), 1)` adds a 1 for every place, also if the same pair comes several times.

</details>

## Theory

### Read the formula

The first factor says: "what is this text about?" The second one: "does this topic use this word?" For "bank", the second factor is large in both topics, so the text decides. For "loan", it is large in one of them only, and pulls the text toward it. By and by, words that occur in the same texts gather in the same topic.

### Where it comes from

The texts and the topics have unknown shares, $\theta$ and $\phi$, with a Dirichlet distribution as the assumption before any counting. One can integrate over both exactly. What is left is the probability of a list of topics alone, and from it the formula for one word given all others. It is the [smoothed share](lm-laplace-smoothing) of the topic in the text, times that of the word in the topic. That both $\theta$ and $\phi$ have disappeared is why the method is called *collapsed*.

### What the two numbers do

A small $\alpha$ says that a text has few topics: a topic that is absent from it has the weight $\alpha$ against counts of 3 or 4. With $\alpha = 100$, every text would be a mixture of all. A small $\beta$ says the same for topics and words.

## Explanation

The topics have no names, and their numbers are an accident of the start. That one of them is "money" is something that *you* read from its words. With another seed, 0 and 1 may be exchanged. So one cannot take the mean of the $\phi$ of two runs.

The result is a sample and not an optimum. A single run can also get stuck for a long time in a mixture in which each topic is a bit of both. One takes several runs, and later sweeps, and compares the likelihood.

One word at a time, in one core, is slow. Libraries such as gensim and scikit-learn use another method, in which each word belongs to all topics in part, much as in [EM](unsupervised-em-algorithm).

LDA sees a text as a bag of words, without any order. Today one often makes a vector of each text with a language model and clusters those. LDA is still at home where one wants to *explain* the result: every text is a list of shares, and every topic a list of words.

The name is unlucky. [Linear discriminant analysis](classification-lda) has the same three letters and nothing to do with this.

## Afterwards

<details>
<summary>By which two questions does LDA choose the topic of a word?</summary>

How frequent the topic is in this text, and how frequent the word is in this topic.

</details>

<details>
<summary>Why must the word be taken out of the counts before its topic is drawn?</summary>

The formula is about its topic *given all others*. With itself in the counts, it would vote for its old topic.

</details>

<details>
<summary>May one compare topic 3 of two runs with each other?</summary>

No. The numbers of the topics are an accident of the start. One has to compare their words.

</details>
