---
name: python-dicts-reading-updating
title: What is missing in the box? (Counter)
tags: [python, dictionaries, counting]
difficulty: Beginner
---

## Statement

You ordered a shelf. The list says four boards, twelve screws and one key. In the box there are four boards, ten screws and two keys. Compare the two as sets, and nothing is missing: there are screws in the box. A set knows *whether* something is there. Here you need to know *how often*, so you count.

`collections.Counter` is a dictionary made for this. It also does something that surprises people: `a + b` and `a - b` drop every entry that is 0 or below.

Write two functions.

- `missing(ordered, box)`: both are lists of names, in which a name stands as often as there are pieces. Return a dictionary with how many pieces of each kind are missing in the box.
- `stock(*days)`: each day is a dictionary from an article to its change: `+5` came in, `-2` went out. Return a dictionary with the sum for each article over all days.

### Example

```python
ordered = ["board"] * 4 + ["screw"] * 12 + ["key"]
box = ["screw"] * 10 + ["board"] * 4 + ["key"] * 2
print(set(ordered) - set(box))
print(missing(ordered, box), missing(box, ordered))
monday, tuesday = {"tea": 5, "milk": 3}, {"tea": -7, "milk": -3, "rice": 2}
print(Counter(monday) + Counter(tuesday))
print(stock(monday, tuesday))
```

```text output
set()
Counter({'screw': 2}) Counter({'key': 1})
Counter({'rice': 2})
Counter({'rice': 2, 'milk': 0, 'tea': -2})
```

The shop has sold two packets of tea that it does not have. With `+`, this debt is gone from the books, and nobody will order tea.

### Rules

- `missing` holds only kinds of which at least one piece is missing.
- `stock` holds every article that stands in at least one of the days, also with a sum of 0 or below.
- The order of the entries does not matter. A `Counter` is a dictionary too and may be returned.
- Nothing that is passed in gets changed. Without any day, the stock is empty.

### Hints

<details>
<summary>Hint 1: when is dropping right?</summary>

In one of the two functions, a number of 0 or below has nothing to say. In the other one it is the most important entry. For which one is `-` between two counters made?

</details>

<details>
<summary>Hint 2: adding without dropping</summary>

A counter has methods that change it in place. `update` adds, `subtract` takes away, and both keep whatever comes out.

</details>

## Theory

### Collections in which things occur more than once

Between a list and a set there is a third kind of collection, the *multiset*: the order does not count, but the number does. A dictionary from each thing to its number describes it completely.

| question | set | multiset |
| --- | --- | --- |
| is it there? | `x in a` | `a[x] > 0` |
| what is in `a` and not in `b`? | `a - b` | for each thing, how many more |
| what is in both? | `a & b` | for each thing, the smaller number |

`Counter` follows this picture: a multiset cannot hold "-2 pieces of tea", so the operators `+`, `-`, `&` and `|` keep only what is above 0. The methods `update` and `subtract` take the counter for what it also is, a dictionary with numbers.

## Explanation

Two texts are anagrams if `Counter(a) == Counter(b)`. A word can be built from a pile of letters if `Counter(word) - Counter(pile)` is empty. Both are the same question as with the shelf.

Reading a counter never fails: `Counter()["tea"]` is 0, and the entry is *not* created. `defaultdict(int)` also gives 0, but it writes the entry down while you look. After a loop that only asks `if d[name] > 3`, such a dictionary holds every name that was asked for, and its length is wrong. With an ordinary dictionary, `d.get(name, 0)` looks without leaving a trace.

`dict.update` and `Counter.update` have the same name and do different things: the first replaces the number, the second adds to it. In `stock`, an ordinary dictionary with `update` would return the changes of the last day.

## Afterwards

<details>
<summary>What does <code>Counter(a=1) - Counter(a=3)</code> return?</summary>

An empty counter. The operators drop everything that is 0 or below. `c.subtract(d)` would leave `a` with -2.

</details>

<details>
<summary>Why is a set not enough to compare an order with what was delivered?</summary>

A set knows only whether something is there, not how often. Two missing screws of twelve cannot be seen.

</details>

<details>
<summary>What happens if you read a key that is not there, in a <code>dict</code>, a <code>Counter</code> and a <code>defaultdict(int)</code>?</summary>

The first raises a `KeyError`. The second returns 0 and stays as it is. The third returns 0 and creates the entry.

</details>
