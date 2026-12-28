---
name: python-sets-operations
title: Rice, no nuts (an index of sets)
tags: [python, sets, search]
difficulty: Intermediate
---

## Statement

Which recipes contain rice and tomatoes, and no nuts? To read all 50,000 recipes for each question is slow. The index at the end of a book does it the other way around: for each word, it lists where the word stands. With such an *inverted index*, a question becomes a calculation with a few sets, and this is how search engines begin.

Write two functions.

- `make_index(recipes)`: `recipes` is a dictionary from a name to the list of its ingredients. Return a dictionary from each ingredient to the *set* of the names that contain it.
- `find(index, wanted, without)`: the set of all names that contain every ingredient in `wanted` and none in `without`. Both are lists.

### Example

```python
index = make_index({
    "risotto": ["rice", "wine", "cheese"],
    "curry": ["rice", "tomato", "nuts"],
    "paella": ["rice", "tomato", "wine"],
    "soup": ["tomato", "onion"],
})
print(sorted(index["rice"]))
print(sorted(find(index, ["rice", "tomato"], ["nuts"])))
print(sorted(find(index, [], ["wine"])), sorted(find(index, ["rice"], [])))
```

```text output
['curry', 'paella', 'risotto']
['paella']
['curry', 'soup'] ['curry', 'paella', 'risotto']
```

### Rules

- If nothing is wanted, every recipe fits that contains nothing from `without`. Each recipe has at least one ingredient, so all names stand in the index.
- An ingredient that no recipe has is no error. Wanted, it leaves nothing. In `without`, it changes nothing.
- An ingredient may stand in a recipe twice.
- `find` changes neither the index nor the two lists. The set that it returns is a new one.

### Hints

<details>
<summary>Hint 1: from words to signs</summary>

"And" between two ingredients is what two sets have in common, `&`. "Without" is `-`. "One of them" is `|`. Write the question of the example with these signs.

</details>

<details>
<summary>Hint 2: where to begin</summary>

If you begin with all names and keep only what each ingredient allows, the question without any wanted ingredient answers itself.

</details>

<details>
<summary>Hint 3: whose set is it?</summary>

`found = index["rice"]` does not copy anything. What does `found &= other` do to the index?

</details>

## Theory

### The more you ask, the less there is

Every wanted ingredient takes something away, and none can add anything. So the answer for two of them lies inside of each single one. And if nothing is wanted, nothing is taken away: the answer is everything. In the same way, a sum of no numbers is 0, a product of none is 1, and `all([])` is `True`. One begins with the value that changes nothing.

This is also where a program can save work. `a & b` walks through the *smaller* set and looks each element up in the larger one. Whoever begins with the rarest ingredient has small sets from then on. If saffron stands in 12 of 50,000 recipes, at most 12 are left to check.

## Explanation

There are two forms of each operation, and they differ in what they change:

| new set | changes the left one |
| --- | --- |
| `a & b`, `a.intersection(b)` | `a &= b`, `a.intersection_update(b)` |
| `a - b`, `a.difference(b)` | `a -= b`, `a.difference_update(b)` |
| <code>a &#124; b</code>, `a.union(b)` | <code>a &#124;= b</code>, `a.update(b)` |

`found = index["rice"]` followed by `found &= index["tomato"]` gives the right answer. It also removes the risotto from the index, and the next person who asks for rice does not find it. The first question works, and the second is wrong. In a test with a single question nobody sees that.

`set.intersection(*sets)` takes any number of sets, but fails for none, because it does not know what "all" would be here.

A real search engine keeps sorted lists of numbers instead of sets, which take much less room, and adds for each entry how often the word occurs. From that it computes in which order the results are shown.

## Afterwards

<details>
<summary>What is an inverted index?</summary>

A dictionary from each word to the documents in which it stands. A search for several words becomes the intersection of a few sets, without reading any document.

</details>

<details>
<summary>What is the difference between <code>a = a & b</code> and <code>a &= b</code> for sets?</summary>

The first makes a new set. The second changes the set itself, so everybody who holds it sees the change.

</details>

<details>
<summary>What should a search without any condition return, and why?</summary>

Everything. Each condition takes something away, and where there is none, nothing is taken away.

</details>
