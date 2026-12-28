---
name: research-seq2seq-reverse-source
title: Read the sentence backwards, and translate it better
tags: [translation, recurrent-networks, data]
difficulty: Beginner
---

## Statement

In 2014, a network learned to translate from English to French: one half reads the sentence word by word, the other half writes. Then the authors turned every English sentence around, last word first. The score rose from 26.2 to 30.6, without a single weight more.

The reason has to do with distances. A network learns that a French word belongs to an English one only if the error gets back from one to the other, and [on its way it fades with each step](seq-rnn-bptt-vanishing-exploding).

- `encoder_batch(sentences, pad=0)` prepares the input. `sentences` is a list of $N$ lists of word numbers. Turn each sentence around, and fill the shorter ones up with `pad` *on the left*, so that the first word of every sentence stands in the last column, right before the writing begins. The result is an array of whole numbers, $(N, S)$, with $S$ the length of the longest sentence.
- `distances(align, S, turned)` measures the steps. A source sentence has $S$ words. Word $p$ (counted from 0) is read at time $p$, or at time $S - 1 - p$ if the sentence is `turned`. Target word $j$ is written at time $S + j$, and it translates source word `align[j]`. Return for each target word how many steps lie between reading and writing, as an array.

### Example

Ten words, translated in the same order. Reading them backwards does not change the mean distance at all. In the last lines each step lets 80% of the error through.

```python
print(encoder_batch([[11, 12, 13], [21], [31, 32]]))
align = np.arange(10)
for turned in (False, True):
    d = distances(align, 10, turned)
    left = 0.8**d
    print(d, "mean", d.mean())
    print("  first word", left[0].round(3), " last word", left[-1].round(3),
          " sum", left.sum().round(2))
```

```text output
[[13 12 11]
 [ 0  0 21]
 [ 0 32 31]]
[10 10 10 10 10 10 10 10 10 10] mean 10.0
  first word 0.107  last word 0.107  sum 1.07
[ 1  3  5  7  9 11 13 15 17 19] mean 10.0
  first word 0.8  last word 0.014  sum 2.2
```

The first word now lies next to its translation. The last one is further away than before.

### Rules

- A sentence may be empty. Then its row is all `pad`. An empty list of sentences gives the shape $(0, 0)$.
- `align` is a list or an array, in any order, and may be shorter or longer than $S$. A source word may be translated more than once, or never.
- The sentences are not changed.

### Hints

<details>
<summary>Hint 1: fill first, then write</summary>

Make an array full of `pad`. Which columns of row $n$ belong to a sentence with 2 words, if the array has 5 columns?

</details>

<details>
<summary>Hint 2: a slice that ends at the end</summary>

`row[-2:]` are the last two numbers. For an empty sentence, `row[-0:]` is not what one thinks: it is the whole row. Count the columns from the left instead.

</details>

## Theory

### The mean stays, the shortest gets shorter

If word $j$ translates word $j$, the distance is $S$ for every word when one reads forwards: it is read at $j$ and written at $S + j$. Backwards it is $2j + 1$, so 1, 3, 5 and so on. The mean of the first $S$ odd numbers is $S$. Nothing was gained on average.

But the error fades exponentially, and there the mean says little. With a factor $\lambda$ for each step, the first case leaves $S \lambda^S$ in all, the second

$$\lambda + \lambda^3 + \lambda^5 + \dots$$

For longer sentences, the first goes to 0 and the second does not. Some words lie so close to their translation that the network learns from them at once.

### Why a few words are enough

At the beginning of the training, the network learns that the words of both sentences have something to do with each other. The first words teach it. And when the first words of a translation are right, the next ones are more likely to be right too, because the network sees what it has written.

## Explanation

The filler belongs on the left. On the right, it would stand between the first word and the translation, and for the short sentences of a batch the advantage would be gone. The network would also have to carry its memory through a row of filler.

Whoever turns around the filled-up row instead of the sentence gets exactly this filler on the correct side by accident: `[21, 0, 0]` becomes `[0, 0, 21]`. It works, as long as the filler was on the right before.

This helps most if both languages have about the same order of words. For a language that puts its verb at the end, other words come close.

With [attention](research-bahdanau-context-vector), each word is one step away from every other one, and the trick became superfluous. What stays is a lesson: before you change the network, look at the distances in the data.

## Afterwards

<details>
<summary>Why did a translator without attention get better when the source sentence was read backwards?</summary>

The first words of the sentence then stand right before their translation. The error reaches them over a few steps, and the network finds a beginning.

</details>

<details>
<summary>How does turning the sentence around change the mean distance between a word and its translation?</summary>

Not at all, if the order of the words is the same. The first words get closer, the last ones move further away.

</details>
