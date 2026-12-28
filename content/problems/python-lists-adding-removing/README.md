---
name: python-lists-adding-removing
title: The list that shrinks under the loop
tags: [python, lists, dictionaries]
difficulty: Beginner
---

## Statement

A loop goes through a list and removes what is not wanted. Afterwards, some of it is still there. The loop remembers only a position. When it removes the item at position 3, all others move up by one, and the neighbor now stands at position 3. The loop goes on to 4 and never sees it.

Write two functions that clean up a collection *in place*: other parts of the program hold the same list or dictionary, and they have to see the change.

- `drop(items, unwanted)`: `unwanted` is a function that says `True` or `False` for an item. Remove from the list all items for which it says `True`. Return how many there were.
- `expire(sessions, now)`: `sessions` is a dictionary from a name to the time at which the session ends. Remove all that are over, that is, whose time is at most `now`. Return their names as a list, in the order of the dictionary.

### Example

First the loop that skips the neighbors.

```python
numbers = [4, 0, 0, 7, 0, 0, 0]
for x in numbers:
    if x == 0:
        numbers.remove(x)
print(numbers)

numbers = [4, 0, 0, 7, 0, 0, 0]
same = numbers
print(drop(numbers, lambda x: x == 0), same)
sessions = {"ada": 10, "bob": 25, "cleo": 12}
print(expire(sessions, now=12), sessions)
```

```text output
[4, 7, 0, 0]
5 [4, 7]
['ada', 'cleo'] {'bob': 25}
```

### Rules

- The list stays the same object, and the dictionary too. What stays in them keeps its order.
- `unwanted` is called exactly once for each item, from the first to the last. It may remember what it has seen.
- If `unwanted` raises an error in the middle, the list is as it was before.
- A list may have a million items: do not search or move all of them for each one that goes.

### Hints

<details>
<summary>Hint 1: two steps instead of one</summary>

Looking and removing get into each other's way. What if you first collect what is to stay, and only then touch the list?

</details>

<details>
<summary>Hint 2: another content, the same list</summary>

`items = […]` ties the name in your function to a new list, and nobody else sees that. An assignment to the slice `items[:]` replaces the content of the list that is there.

</details>

## Theory

### What the loop does

A `for` loop over a list asks for `items[0]`, `items[1]` and so on, until there is nothing at the next position. Four items, and both zeros should go:

```text
position 0:  4  0  0  7      4 stays
position 1:  4  0  0  7      the 0 goes, the others move up
position 2:  4  0  7         the 7 is next: the second 0 is at position 1 now
```

So exactly those survive that follow directly after one that was removed. In a test with a single unwanted item, all looks well.

A dictionary is stricter. If its size changes while a loop goes through it, the next step raises `RuntimeError: dictionary changed size during iteration`. A list gives no such warning.

## Explanation

To loop over a copy, `for x in items[:]: if …: items.remove(x)`, does not skip anything. It still has two faults. `remove` searches from the front for the first *equal* item, which may be another one than the one in your hand. And each removal moves all that stand behind it: for a million items of which half go, that is on the order of $10^{11}$ steps.

With a new list and `items[:] = kept`, each item is looked at once and moved once. And as long as `unwanted` is still asking, nothing has changed yet. If it fails, there is nothing to repair.

For the dictionary, the names to remove are collected first, and the loop that deletes goes through *them*. If only a few go, this is also faster than to build the dictionary anew.

If nobody else holds the list, a new one is the simpler choice: `kept = [x for x in items if …]`.

## Afterwards

<details>
<summary>You remove items from a list while a loop goes through it. Which ones are skipped?</summary>

Those that stand directly behind a removed one. They move up to the position that the loop has already dealt with.

</details>

<details>
<summary>What is the difference between <code>items = kept</code> and <code>items[:] = kept</code>?</summary>

The first ties the name to another list, and all other names still see the old one. The second replaces the content of the same list, and everybody sees it.

</details>

<details>
<summary>What happens if you delete a key from a dictionary while a loop goes through it?</summary>

The next step of the loop raises a `RuntimeError`. Collect the keys first, for example with `list(...)`, and delete afterwards.

</details>
