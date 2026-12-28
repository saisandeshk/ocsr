---
name: production-synthetic-data-quality-filter
title: Trust an answer that comes twice
tags: [data, synthetic-data, algorithms]
difficulty: Intermediate
---

## Statement

A large model writes new exercises, and it also writes the solutions. Nobody knows whether they are right. But one can ask it to solve each exercise eight times, without showing it the earlier attempts. If six of the eight arrive at the same number, it is probably right. If all eight differ, the exercise is unclear or too hard, and it goes.

The second trouble is monotony. After a thousand exercises, the model writes the same one about apples and trains again, with other numbers. So a new exercise is taken only if it is different enough from all that were taken before.

- `agreed(answers, needed)` returns the most frequent answer if at least `needed` of the attempts gave it, and otherwise `None`. An attempt that gave no answer is `None` in the list and never counts. If two answers are equally frequent, there is no agreement.
- `likeness(one, other)` compares two texts: the number of words that both have, divided by the number of words in either. Each word counts once, in small letters. A word consists of letters only, so numbers and signs are left out. Two texts without any words have a likeness of 1.
- `select(candidates, needed, limit)` goes through candidates in order, dicts with `"question"` and `"answers"`. It keeps those whose answers agree and whose question has a likeness *below* `limit` with every question kept so far. Return a list of dicts with `"question"` and `"answer"`.

### Example

The second exercise is the first one with other numbers. In the third, nobody agrees.

```python
rows = [
    ("Tom has 5 apples and eats 2. How many are left?", [3, 3, 3, 7]),
    ("Tom has 9 apples and eats 4. How many are left?", [5, 5, 5, 5]),
    ("A train is late. When does it arrive?", [8, None, 9, 12]),
    ("A box weighs 3 kg. What do 7 weigh?", [21, 21, 10, 21]),
]
candidates = [{"question": q, "answers": a} for q, a in rows]
for pair in select(candidates, needed=3, limit=0.6):
    print(pair)
print(round(likeness("Two red cars.", "2 RED bikes and two cars"), 2))
```

```text output
{'question': 'Tom has 5 apples and eats 2. How many are left?', 'answer': 3}
{'question': 'A box weighs 3 kg. What do 7 weigh?', 'answer': 21}
0.6
```

### Rules

- `needed` is at least 1.
- A candidate that is not kept does not stand in the way of later ones.
- Answers can be numbers or texts, and are compared with `==`.

### Hints

<details>
<summary>Hint 1: the best two</summary>

`Counter(...).most_common(2)` gives the two most frequent answers with their counts. What has to hold for both of them?

</details>

<details>
<summary>Hint 2: words out of letters</summary>

`re.findall` with a pattern for letters only finds the words, whatever stands between them. `[^\W\d_]+` means letters in any language.

</details>

## Theory

### Why agreement is a good sign

There are many ways to go wrong, and they [scatter](research-sc-majority-vote). A right solution leads to the same number every time. If a model is right in 60 % of its attempts and its mistakes are spread widely, six equal answers of eight are hardly ever wrong.

The method has a blind spot. A mistake that the model makes *every* time looks like agreement. So it finds exercises that the model can solve, not those that it could learn the most from. Those with four of eight would be the interesting ones, and they need somebody who knows better: a larger model, a program that is run, a person.

### Why other numbers do not make a new exercise

The likeness ignores numbers on purpose. "Tom has 5 apples" and "Tom has 9 apples" teach the same. The limit decides how much variety is asked for. The project that made this kind of filter known used a limit of 0.7 for a similar measure, and threw out more than half of what its model wrote.

## Explanation

Comparing with everything that was kept takes longer and longer. With a million exercises, one uses [signatures](txf-llmeng-deduplication) to find the few that could be alike.

The order matters: whoever comes first is kept. If one has a measure of quality, one sorts by it first, so that of two similar exercises the better one stays.

Checking the answers comes before comparing the questions, and that has a reason too. If an unclear exercise were kept for comparison, it would push out a good one that is like it.

## Afterwards

<details>
<summary>How can one check generated solutions without knowing the right ones?</summary>

Let the model solve each exercise several times and keep those with the same answer in most attempts. Mistakes scatter, right solutions meet.

</details>

<details>
<summary>What is the blind spot of keeping only exercises on which a model agrees with itself?</summary>

A mistake that it makes every time looks right. And the exercises that are left are those that it can solve already.

</details>
