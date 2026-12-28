---
name: python-sets-basics
title: The classes that swapped their numbers overnight (sets have no order)
tags: [python, sets, reproducibility]
difficulty: Beginner
---

## Statement

A model does not learn "cat" and "dog", it learns class 0 and class 1. The numbers were given like this: `{name: i for i, name in enumerate(set(labels))}`. The training worked. The next morning, the program that uses the model runs the same line, and for it "dog" is 0. All answers are wrong, with great confidence.

```text
$ python -c "print(list(set(['cat', 'dog', 'bird'])))"
['bird', 'dog', 'cat']
$ python -c "print(list(set(['cat', 'dog', 'bird'])))"
['cat', 'bird', 'dog']
```

A set has no order. For texts, the order in which you see them even changes from one start of Python to the next. So whenever a number, a file or a report comes out of a set, somebody has to decide on the order. Write three functions that do.

- `class_ids(labels)`: a dictionary from each different label to a number from 0 on, in alphabetical order.
- `unique(items)`: a list of the different items, in the order in which they first appear.
- `vocabulary(words, size)`: a dictionary from the `size` most frequent words to their numbers from 0 on. The most frequent one gets 0. Equally frequent ones go in alphabetical order.

### Example

```python
labels = ["dog", "cat", "dog", "bird", "cat", "dog"]
print(class_ids(labels))
print(unique(labels))
print(vocabulary("the cat and the dog and the bird".split(), size=4))
```

```text output
{'bird': 0, 'cat': 1, 'dog': 2}
['dog', 'cat', 'bird']
{'the': 0, 'and': 1, 'bird': 2, 'cat': 3}
```

### Rules

- Alphabetical is what `sorted` makes of texts, so capital letters come before small ones.
- If the same labels come in another order, `class_ids` and `vocabulary` return the same.
- If there are fewer different words than `size`, all of them are in the vocabulary.
- The items of `unique` can be keys of a dictionary, and need not be comparable with each other. There may be a million of them: do not search through the result for each one.

### Hints

<details>
<summary>Hint 1: a set for the question, a list for the order</summary>

A set answers quickly whether something was there already. It is the right tool for that, as long as nobody walks through it. There is another collection that does both: the keys of a dictionary stay in the order in which they were put in.

</details>

<details>
<summary>Hint 2: two wishes in one key</summary>

The most frequent first, and among equals from A to Z: one direction goes down, the other up. With numbers, a minus turns the direction around.

</details>

## Theory

### Where the order of a set comes from

A set stores each element at a place that follows from its hash, and walks through its places from the front to the back. For small whole numbers the hash is the number, so `{3, 1, 2}` looks sorted, which misleads many people. For texts, Python mixes a random number into the hash at each start. Otherwise somebody could send a web server thousands of names that all fall into the same place, and bring it to a standstill.

So a program with a set in the wrong place can give a different result on each run, and the tests see it only sometimes. If you suspect this, start it a few times with `PYTHONHASHSEED=0`, `1`, `2`: with the same value, the order is always the same. That is for finding the place, not for repairing it.

A dictionary is different. Since Python 3.7, its keys have the order in which they were put in, in every run.

## Explanation

The best answer to the swapped classes is to store the numbers together with the model, and never compute them a second time. A sorted order is the second best: it holds as long as the labels are the same. If a new class "ant" comes, all the others move up by one.

`Counter(words).most_common(size)` looks like the solution for the vocabulary. Among equally frequent words it takes the one that came first in the text. So the vocabulary depends on the order of the files, and at its edge it decides which words are in it at all.

There is one more place where the order counts without being seen. A sum of `float` numbers depends a little on the order in which they are added. `sum(set_of_floats)` is the same from run to run, since numbers have fixed hashes. With objects of your own, it need not be.

## Afterwards

<details>
<summary>Why can <code>enumerate(set(labels))</code> give other numbers tomorrow?</summary>

A set of texts is walked through in the order of the hashes, and Python mixes a new random number into them at each start.

</details>

<details>
<summary>How do you remove duplicates and keep the order?</summary>

`list(dict.fromkeys(items))`. The keys of a dictionary stay in the order in which they were put in.

</details>

<details>
<summary>What is the catch with <code>Counter.most_common(n)</code>?</summary>

Equally frequent elements come in the order in which they first appeared. So at the edge, the order of the input decides who is in.

</details>
