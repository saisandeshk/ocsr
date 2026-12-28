---
name: python-tuples-immutability
title: Have I run this experiment already? (freeze)
tags: [python, tuples, hashing]
difficulty: Intermediate
---

## Statement

Every experiment has its settings: a dictionary, with lists and more dictionaries in it. Before a run of ten hours starts, you want to know whether the same settings have been run before. The quick way is a dictionary with the settings as the key. But a dictionary cannot be a key, a list neither, and a tuple only if everything in it can. What may change cannot be found again by its content.

So make a frozen copy that cannot change. Write two functions.

- `freeze(value)` returns something that can be a key, for a value built from dictionaries, lists, tuples, sets and plain values such as numbers, texts and `None`, nested in any way. Two values that are the same get equal keys, and two that differ get different ones.
- `first_runs(configs)` takes a list of such settings and returns for each the position of the first one in the list that is the same.

### Example

The third is the first one in another order. A tuple counts as a list, since a tuple that is stored as JSON comes back as a list.

```python
configs = [
    {"rate": 0.1, "layers": [64, 64], "data": {"name": "cats", "size": 100}},
    {"rate": 0.1, "layers": [64, 32], "data": {"name": "cats", "size": 100}},
    {"data": {"size": 100, "name": "cats"}, "layers": (64, 64), "rate": 0.1},
]
print(first_runs(configs))
runs = {freeze(configs[0]): "0.93"}
print(freeze(configs[2]) in runs, freeze(configs[1]) in runs)
try:
    hash((1, [2, 3]))
except TypeError as problem:
    print(problem)
```

```text output
[0, 1, 0]
True False
unhashable type: 'list'
```

### Rules

- What counts as the same: dictionaries with the same keys and the same values, in any order. Lists and tuples with the same items in the same order. Sets with the same items. Plain values that are equal with `==`.
- A list is never the same as a dictionary or a set, also if they are empty, and also if the list holds the pairs of the dictionary: `[["a", 1]]` and `{"a": 1}` differ.
- The keys of a dictionary can be of different types, such as `1` and `"1"`, which cannot be sorted together.
- What `freeze` returns is only looked up and compared. Its form is up to you. Nothing that is passed in gets changed.

### Hints

<details>
<summary>Hint 1: what for what?</summary>

For a list there is the tuple, and for a set the `frozenset`. A dictionary is a collection of pairs in which the order does not count. Which of the two fits?

</details>

<details>
<summary>Hint 2: inside, too</summary>

A tuple with a list in it is still not a key. So freeze each item first, with the same function. What does the function return for a plain value?

</details>

<details>
<summary>Hint 3: keep the kinds apart</summary>

If the result says what it was made from, such as `("list", …)`, a list and a dictionary can never be mixed up.

</details>

## Theory

### Why a list cannot be a key

A dictionary computes a number from the key, the *hash*, and stores the entry in a place that depends on it. To find the entry again, it computes the number again. If the key were a list, and somebody appended to it in the meantime, the number would be another one. The dictionary would look in the wrong place, and the entry would be there and not be found.

So Python demands two things of a key. Equal keys have equal hashes, and the hash never changes. Numbers, texts and tuples cannot change, so their hash is computed from their content. For a tuple, that needs the hash of each item, which is why a list inside is an error.

"Cannot change" holds only for the tuple itself. In `t = ([], 1)`, nobody can put another object into `t[0]`, but the list that stands there can grow.

## Explanation

`frozenset` of pairs is what makes the order of a dictionary disappear. `tuple(sorted(value.items()))` does the same as long as all keys can be compared, and fails for `1` next to `"1"`.

A text made by `json.dumps(config, sort_keys=True)` is a common shortcut. It is good if the settings came from a JSON file. Otherwise, the keys `1` and `"1"` become the same text, sets raise an error, and `1` and `1.0` become different.

A frozen key lives as long as the program does. To recognize an experiment tomorrow, the hash has to be the same in each program, and Python's `hash` of a text is not. Then take the text and [SHA-256](python-content-hash-and-cache-path).

If you define such settings yourself, `@dataclass(frozen=True)` gives you objects that cannot be changed and can be keys, as long as their fields can.

## Afterwards

<details>
<summary>Why can a list not be a key of a dictionary?</summary>

The dictionary finds an entry by a number computed from the content of the key. If the content changes, the number changes, and the entry is not found any more.

</details>

<details>
<summary>Can every tuple be a key?</summary>

No, only if everything in it can. `(1, [2])` raises a `TypeError`.

</details>

<details>
<summary>What do you use as a key for a set, and what for a dictionary?</summary>

A `frozenset` of the items, and a `frozenset` of the pairs of key and value, with the values frozen too.

</details>
