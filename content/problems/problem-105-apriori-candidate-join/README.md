---
name: problem-105-apriori-candidate-join
title: Do not ask about sets that have no chance (Apriori)
tags: [association-rules, search]
difficulty: Intermediate
---

## Statement

Which items are often bought together? A shop with 100 items has $2^{100}$ possible sets, and nobody can count them all. One thought removes nearly all of them: if few baskets hold bread and tea, then no more of them hold bread, tea and lemon. A set can only be frequent if every part of it is.

So work upward. Count the single items and keep the frequent ones. Build pairs from these only, count them, keep the frequent ones, build sets of three, and so on until nothing is left. A set is a tuple of items in ascending order.

- `candidates(frequent)` gets all frequent sets with $k$ items, as a list of tuples. It returns the sets with $k + 1$ items that still have a chance: those of which *every* part with $k$ items is in `frequent`.
- `frequent_sets(baskets, min_count)` returns a dictionary with every set that is in at least `min_count` baskets, and in how many. `baskets` is a list of lists of items.

### Example

From five pairs, two sets of three have a chance. The set (1, 3, 4) does not, since (3, 4) is missing. In the small shop, bread and butter are only bought together: the pair is as frequent as each of them alone.

```python
print(candidates([(1, 2), (1, 3), (1, 4), (2, 3), (2, 4)]))
baskets = [
    ["bread", "butter", "jam"],
    ["bread", "butter", "tea"],
    ["bread", "butter", "jam", "tea"],
    ["jam", "tea"],
]
for items, count in frequent_sets(baskets, min_count=2).items():
    print(count, *items)
```

```text output
[(1, 2, 3), (1, 2, 4)]
3 bread
3 butter
3 jam
3 tea
3 bread butter
2 bread jam
2 bread tea
2 butter jam
2 butter tea
2 jam tea
2 bread butter jam
2 bread butter tea
```

### Rules

- `candidates` returns its sets in ascending order, each of them once. The order in `frequent` does not matter.
- Build the candidates from the frequent sets, and not from all combinations of the items: with 2,000 frequent pairs this has to be quick.
- An item that is in a basket twice counts once. Items can be numbers or texts, but not mixed.
- The order in the dictionary does not matter.

### Hints

<details>
<summary>Hint 1: which two sets make a larger one</summary>

(1, 2) and (1, 3) make (1, 2, 3). So do (1, 2) and (2, 3), and (1, 3) and (2, 3). If you only join sets that agree in all but the last item, how often is each larger set built?

</details>

<details>
<summary>Hint 2: the parts</summary>

A set with $k + 1$ items has $k + 1$ parts with $k$ items. `itertools.combinations` lists them. In what kind of collection can you look each of them up quickly?

</details>

<details>
<summary>Hint 3: one round</summary>

Each round needs a list of candidates and leaves the frequent ones among them, from which the next list is made. What is the list for the first round? When do you stop?

</details>

## Explanation

Joining only sets with the same beginning builds each larger set exactly once: (1, 2, 3) comes from (1, 2) and (1, 3) and from no other pair. Nothing is lost, since a set can only be frequent if these two parts are.

The join alone looks at two of the parts. The second step looks at all of them, and this needs no look at the baskets. For 2,000 random baskets with 100 different items and a minimum count of 20, the join gives 2,406 sets of three, and after the second step 125 are left to count. In total, 5,176 sets are counted out of $2^{100}$.

How much work it is depends on `min_count`. The set with all items of a frequent basket has $2^n$ parts, which are all frequent too, and each is listed. If 30 items are always bought together, that is a billion sets. With a low limit, the method drowns.

There are faster methods that avoid building candidates, such as FP-growth, which puts the baskets into a tree. The thought is the same in all of them, and it is useful elsewhere: if a property can only get lost when something is added, a failure rules out everything larger.

Being frequent is not yet interesting. Bread and butter may be together often because everybody buys bread. The [lift](problem-106-support-counting) tells the two apart.

## Afterwards

<details>
<summary>Which thought makes it possible to find frequent sets without trying them all?</summary>

A set can only be frequent if every part of it is. So one builds larger sets only from frequent smaller ones.

</details>

<details>
<summary>How are the candidates with k + 1 items made?</summary>

Join two frequent sets with k items that agree in all but the last, and drop the result if any of its parts with k items is not frequent.

</details>
