---
name: research-w2v-cbow-mean
title: Guess the word in the middle (CBOW)
tags: [word-vectors, gradients, softmax]
difficulty: Intermediate
---

## Statement

"The ___ eats." You can guess what is missing, and a small network can learn from guesses like this what words mean. The model is called *continuous bag of words*, CBOW. It averages the vectors of the words around the gap, without regard to their order, and compares the mean with every word of the dictionary.

`V`, $(N, D)$, has a vector for each word as a neighbor, `U`, $(N, D)$, one for each word in the middle. For the neighbors $c_1, \dots, c_n$ and the missing word $o$:

$$h = \frac{1}{n} \sum_{k=1}^{n} V_{c_k} \qquad p_j = \frac{e^{U_j \cdot h}}{\sum_i e^{U_i \cdot h}} \qquad L = -\ln p_o$$

Write two functions:

- `cbow_step(V, U, context, o)` returns the triple of the loss, its gradient with respect to `V`, $(N, D)$, and its gradient with respect to `U`, $(N, D)$. `context` is a list of word numbers.
- `examples(ids, window)` returns the list of pairs `(context, o)` for a text, `ids`, a list of word numbers. The context of a place are the words at most `window` places before and after it, in the order of the text. At the ends, there are fewer.

`loss_and_gradients(v, U, o)` from another page is there for you. It does everything that comes after $h$.

### Example

Eight short sentences about two animals. After the training, the network guesses.

```python
text = "the cat eats . the dog eats . a cat sleeps . a dog sleeps . "
text += "the cat drinks milk . the dog drinks water . a cat runs . a dog runs ."
words = sorted(set(text.split()))
pairs = examples([words.index(w) for w in text.split()], 1)
rng = np.random.default_rng(0)
V, U = rng.normal(size=(2, len(words), 6)) / 10
for _ in range(300):
    for context, o in pairs:
        _, dV, dU = cbow_step(V, U, context, o)
        V, U = V - 0.1 * dV, U - 0.1 * dU
for gap in ("the _ eats", "a _ sleeps", "drinks _ ."):
    h = np.mean([V[words.index(w)] for w in gap.split() if w != "_"], axis=0)
    p = np.exp(U @ h) / np.exp(U @ h).sum()
    best = np.argsort(-p)[:3]
    print(f"{gap:11}", " ".join(f"{words[i]} {p[i]:.2f}" for i in best))
```

```text output
the _ eats  . 0.55 dog 0.23 cat 0.22
a _ sleeps  . 0.49 dog 0.26 cat 0.24
drinks _ .  water 0.52 milk 0.46 dog 0.01
```

Cats and dogs eat, but the network puts the dot first. In the text stands "eats . the" as well, and for a bag of words, this is the same context as "the _ eats".

### Rules

- A word can appear several times in a context. It then counts that often in the mean and in the gradient.
- The rows of words that are not in the context have a gradient of 0 in `V`.
- A text has at least two words, and no context is empty.
- `V` and `U` are not changed.

### Hints

<details>
<summary>Hint 1: from the mean back to the words</summary>

The gradient with respect to $h$ is one vector. Each word of the context has a share of $1/n$ in $h$, so it gets $1/n$ of this gradient.

</details>

<details>
<summary>Hint 2: a word that appears twice</summary>

`dV[context] += g` adds only once, even if a number is twice in `context`. `np.add.at(dV, context, g)` adds for each.

</details>

## Explanation

All words of a context get the same push, whether they were helpful or not. The word "the" is often there and is moved in all directions, so it ends up saying little. A rare word is moved seldom and always shares the push with its neighbors. This is why CBOW is fast and good for frequent words, and the [reverse model](research-w2v-skipgram-prob), which guesses the neighbors from the middle, does better on rare ones: there each word gets the whole gradient of each of its pairs.

The mean forgets the order, and the dot in the example is the price. "Dog bites man" and "man bites dog" are the same bag. So the words around a gap can say what kind of word is missing, but not who did what. Models that read order need [positions](research-sinusoidal-positional-encoding) or a network that goes from word to word.

Guessing the missing word has outlived the model. BERT is trained on the same task, with a transformer in place of the mean. As here, the network has to look at both sides of the gap.

The softmax over the whole dictionary is the expensive part. For real dictionaries, it is replaced by [a few random wrong words](lm-skip-gram-negative-sampling).

## Afterwards

<details>
<summary>How is the gradient shared among the words of the context?</summary>

Each gets $1/n$ of the gradient of the mean, all the same. A word that is there twice gets two shares.

</details>

<details>
<summary>Why do cat and dog get similar vectors?</summary>

They fill the same gaps. For the same context, the network must give both a high probability, so their rows in $U$ have to point in similar directions.

</details>

<details>
<summary>What does the word "bag" in the name say?</summary>

That the order of the words around the gap is lost. Only which words are there, and how often, enters the mean.

</details>
