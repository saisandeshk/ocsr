---
name: python-iteration-map-filter
title: Build your own map and filter
tags: [python, iteration, generators]
difficulty: Beginner
---

## Statement

`map` puts every item through a function, and `filter` lets only some of them pass. Both hand out their results one by one. You have used them, and here you build them, as generators.

`my_map(function, *sources)` hands out `function(x)` for each item. With several sources, it takes one item from each and calls `function(x, y, …)`. It ends as soon as one of the sources ends.

`my_filter(predicate, items)` hands out the items for which `predicate(item)` is true, unchanged and in their order. If `predicate` is `None`, it lets pass whatever counts as true by itself.

### Example

```python
print(list(my_map(len, ["one", "three", ""])))
print(list(my_map(pow, [2, 3, 4], [5, 2])))
print(list(my_filter(str.isdigit, ["7", "x", "12"])))
print(list(my_filter(None, ["a", "", 0, None, 5])))
```

```text output
[3, 5, 0]
[32, 9]
['7', '12']
['a', 5]
```

### Rules

- Both are lazy: the function is called for an item only when its result is asked for, and nothing is computed in advance.
- The built-in `map`, `filter` and `itertools` are not used.
- The sources can be anything that one can walk through, also without an end.

### Hints

<details>
<summary>Hint 1: several sources side by side</summary>

There is a built-in function that walks through several things at once, hands out a tuple in each round, and stops at the shortest. How do you hand it a tuple of sources, and how do you hand the tuple on to the function?

</details>

<details>
<summary>Hint 2: what counts as true</summary>

`if item:` asks whether the item counts as true by itself. `bool` does the same and is a function. Could it take the place of `None`?

</details>

## Theory

### Which one to write

`map(str.strip, lines)` and `(line.strip() for line in lines)` do the same. If the function is there already and has a name, `map` is short and clear. As soon as you need a `lambda`, the generator expression reads better: `(x * 2 for x in xs)` against `map(lambda x: x * 2, xs)`. The same goes for `filter`.

### One at a time, through all steps

Chain the two, `my_map(f, my_filter(p, items))`, and look at the order of the calls. The first item goes through `p` and then through `f` before the second one is even looked at. The steps do not wait for each other, and nothing is stored between them. This is what makes a chain of generators a *pipeline*.

## Explanation

`for args in zip(*sources): yield function(*args)` has two stars with opposite meanings. The first one hands the sources to `zip` as separate arguments, the second one the items to the function.

For `None`, one line at the beginning is enough: `predicate = predicate or bool`. The loop then has a single case.

The names of the module `itertools` are worth reading through once. `takewhile` stops at the first item that does not fit, `filterfalse` keeps what `filter` drops, and `starmap` takes its arguments from tuples that are already packed.

## Afterwards

<details>
<summary>In which order do the functions run in `map(f, filter(p, items))`?</summary>

For each item by itself: first `p`, then `f` if it passed, and only then comes the next item.

</details>

<details>
<summary>What does `map(f, a, b)` do if `a` is longer than `b`?</summary>

It ends with `b`. The rest of `a` is not used, and there is no error.

</details>
