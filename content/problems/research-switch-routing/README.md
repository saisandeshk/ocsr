---
name: research-switch-routing
title: When an expert is full
tags: [mixture-of-experts, routing, algorithms]
difficulty: Advanced
---

## Statement

In a [mixture of experts](txf-llmeng-mixture-of-experts), the router sends each word to the expert that suits it best. On a large computer, every expert lives on a card of its own, and a card wants to know beforehand how many words will come. So each expert gets a fixed number of *seats*. If more words want to go to it than it has seats, some have to go without. They skip this layer, and thanks to the residual connection, they pass on unchanged.

Who has to go without? The simplest rule serves the words in their order, and then the last words of a text are always the losers. A better one gives the seats to those that want them most, and lets the others try their second choice.

- `assign(scores, seats)` gives each word a seat. `scores` is $(N, E)$, and each expert has `seats` seats. It works in rounds:
  1. Each word without a seat applies to the best expert that has not turned it down yet, the one with the highest score.
  2. Each expert looks at all words that apply to it *and* those that already sit there. It keeps the `seats` words with the highest scores for it, and turns down the others, also ones that had a seat before.
  3. The rounds end when no word applies any more: each one has a seat or was turned down by all experts.

  Return an array $(N,)$ with the number of the expert for each word, or $-1$ for none.
- `dropped(scores, seats)` returns the share of the words that go without if each word may apply to its *first* choice only, a `float`. The experts keep whom they like best, as above.

### Example

Four words, two experts with two seats each. Three words prefer expert 0. The one that wants it least has to try the other one.

```python
scores = np.array([[5.0, 1.0], [2.0, 1.5], [4.0, 3.0], [0.0, 6.0]])
print(assign(scores, seats=2), dropped(scores, seats=2))
print(assign(scores, seats=1), dropped(scores, seats=1))
```

```text output
[0 1 0 1] 0.25
[ 0 -1 -1  1] 0.5
```

### Rules

- No two scores in a row are equal, and no two in a column.
- `seats` is at least 1.
- `scores` is not changed.

### Hints

<details>
<summary>Hint 1: a list for each word</summary>

Sort the experts for each word by its scores, once. Then a number for each word says how far down its list it has come.

</details>

<details>
<summary>Hint 2: one word at a time is fine too</summary>

The result does not depend on the order in which the words apply. So you can take any word without a seat, let it apply to its next expert, and put whoever is turned down back into the queue.

</details>

<details>
<summary>Hint 3: who has to leave</summary>

If an expert has more words than seats, the one with the lowest score has to go. A heap gives it at once.

</details>

## Theory

### A marriage problem

This is the method of Gale and Shapley from 1962, for which there was a Nobel Prize in economics. Schools choose pupils like this in many cities, and hospitals choose young doctors. The result is *stable*: there is no word and no expert that would both rather have each other than what they got. If a word prefers another expert to its own, that expert turned it down for words that it likes better.

It also does not matter in which order the words apply. That is a surprise, and it can be proved: no word is ever turned down by an expert with which it could be in any stable result.

### What real models do

The first large models with experts kept it simple. Each word has one try, or two, and who comes too late is dropped. With some spare seats and a [balanced router](research-switch-load-balancing), few words are lost. A dropped word is no disaster, since the residual connection carries it on.

## Explanation

Serving the words in their order has another flaw beside being unfair: the result for a word depends on the words *before* it in the batch, also those of other texts. Then the same question gets another answer when somebody else asks at the same time. With a limit on the seats, any rule has this problem. That is why programs that answer people mostly work without a limit, and only the training has one.

`dropped` needs no rounds. Each expert counts who wants it, and everybody beyond its seats goes without.

The number of tries is at most $N \cdot E$, since no word applies twice to the same expert.

## Afterwards

<details>
<summary>What happens to a word whose expert has no seat left?</summary>

It skips the layer, or tries its second choice. The residual connection passes it on unchanged.

</details>

<details>
<summary>When is an assignment of words to experts called stable?</summary>

If no word and no expert would both prefer each other to what they have.

</details>
