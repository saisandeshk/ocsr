---
name: problem-22-entropy-of-a-distribution
title: How many yes-or-no questions does it take?
tags: [math, information-theory, compression]
difficulty: Intermediate
---

## Statement

I have picked one of eight animals, and you find it with yes-or-no questions. If all are equally likely, three questions are enough: each one halves what is left. But if I pick the cat half of the time, you should ask "is it the cat?" first. Rare animals then take more questions, and on average you need fewer.

The best plan is built from its end. Take the two least likely animals and make them one group: the question that tells them apart will be the last one, and it is asked only if it is one of the two. The group now counts as a single animal with the sum of both probabilities. Go on until only one group is left.

Write `questions(p)`. `p` holds the probabilities, $(K,)$. Return how many questions this plan needs on average, as a `float`.

### Example

With four equally likely animals, 2. With one likely and three rare ones, 1.5, though the rare ones may take 3. For comparison, the *entropy* $-\sum_i p_i \log_2 p_i$ of the distribution: no plan can do better.

```python
print(questions(np.array([0.25, 0.25, 0.25, 0.25])))
p = np.array([0.7, 0.1, 0.1, 0.1])
print(round(questions(p), 3), round(float(-np.sum(p * np.log2(p))), 3))
```

```text output
2.0
1.5 1.357
```

### Rules

- The probabilities add up to 1. Those that are 0 can be left out, since such an animal is never picked.
- If only one animal is possible, no question is needed.
- For equal probabilities, it does not matter which two you join. The average is the same.
- `p` is not changed.

### Hints

<details>
<summary>Hint 1: what does one group cost?</summary>

Each time you join two groups, you add one question. How likely is it that this question gets asked?

</details>

<details>
<summary>Hint 2: always the two smallest</summary>

After joining, the new group goes back among the others. `heapq` hands out the smallest one quickly. Sorting again each time also works.

</details>

## Theory

### Why the average is the sum of all joined groups

An animal is asked about once for each group that it is in. So the average number of questions is $\sum_i p_i \cdot (\text{number of groups that contain } i)$. Sort this sum by groups instead of animals, and each group contributes the sum of its probabilities. One can add these up while building the plan, and needs no tree.

### Why entropy is the limit

With $q$ questions one can tell $2^q$ cases apart. If $p_i = 2^{-q}$, a perfect plan has room for the animal $i$ at the depth $q = -\log_2 p_i$. For probabilities that are powers of one half, the plan above does it exactly for all, and the average is

$$H = -\sum_i p_i \log_2 p_i$$

For other probabilities the ideal depths are no whole numbers. Then the average is more than $H$, and always less than $H + 1$.

## Explanation

In the second example, the plan first asks about the likely animal. Then it needs 0.3 of the time a second question, and 0.2 of the time a third: $1 + 0.3 + 0.2 = 1.5$. The entropy is 1.357.

Write 1 for yes and 0 for no, and the answers become a code: a short one for the frequent letters and a long one for the rare. This is the *Huffman code*, which works inside of ZIP, PNG and JPEG files. No separators are needed, since no code is the beginning of another one.

The loss against the entropy is largest if one case is nearly certain. With the probabilities 0.99 and 0.01, the entropy is 0.08 bits, but one question is the least one can ask. The way out is to ask about several draws at once: "were the last ten all cats?" Arithmetic coding takes this to the end, and comes as close to the entropy as one likes.

A [decision tree](decision-trees-information-gain) plays the same game with a table of data. It cannot choose its questions freely, though. It has to ask about the columns, and takes those that tell most.

## Afterwards

<details>
<summary>How do you build the best plan of yes-or-no questions?</summary>

From the end: join the two least likely cases to one, again and again, until one is left.

</details>

<details>
<summary>What does entropy have to do with questions?</summary>

It is the lower limit for the average number of yes-or-no questions. The best plan needs less than one question more.

</details>

<details>
<summary>When does the best plan reach the entropy exactly?</summary>

If all probabilities are powers of one half.

</details>
