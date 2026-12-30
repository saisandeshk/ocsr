---
name: repl-text-together
title: Two people type at the same place, without a server (a CRDT for text)
tags: [distributed-systems, replication, trees]
difficulty: Mastery
---

## Statement

Two people write in the same document, each on their own device. Each letter appears at once, also in a train without a connection, and is sent to the other one later. "Insert an x at place 5" is of no use then: the other person has written something in the meantime, and place 5 is somewhere else. Still, when all changes have arrived, in whatever order, both must see the same text, and words that were typed at the same place must not be shuffled into each other.

The way out: a letter never gets a number for its place. It gets a *name* that no other letter has, and it hangs on another letter by that one's name. Together, all letters form a tree.

- The name is a pair: the name of the copy where the letter was typed, and how many letters were typed there before.
- A `Letter(char, parent, side)` hangs on the letter with the name `parent`, on its `"left"` or its `"right"` side. `parent` is `None` for a letter that hangs on nothing. Its side is `"right"`.
- To read the text, begin with the letters that hang on nothing. For each letter, first read everything on its left side, then the letter, then everything on its right side. Several letters on the same side of the same parent are read in the order of their names.

Write one function and the methods of a class. A *change* is a pair `(letters, gone)`: a dictionary from names to new letters, and a set with the names of removed ones.

- `order(letters)` returns the list of the names in the order in which they are read. `letters` is a dictionary from names to letters.
- `Copy(name)` is the copy of one person. `letters` has all letters that this copy knows, and `gone` the names of those that were removed.
    - `text()` returns the visible text.
    - `insert(place, text)` writes `text` behind the first `place` visible letters and returns the change. The first new letter hangs on the visible letter before it, on the right. If something hangs there on the right already, it hangs instead on the left of the letter that comes *next* in `order`, visible or not. Each further letter hangs on the right of the one before it.
    - `delete(place, count)` removes `count` visible letters after the first `place` ones and returns the change.
    - `merge(letters, gone)` takes over a change, or everything that another copy has.

### Example

Ann and Bob both add something to the list in the same gap, and Ann also removes the word that Bob's words follow. Then they exchange what they have done.

```python
ann, bob = Copy("ann"), Copy("bob")
bob.merge(*ann.insert(0, "tea, salt"))
for name, letter in list(bob.letters.items())[:2]:
    print(name, letter)

one = ann.insert(5, "milk, ")
two = ann.delete(0, 5)
three = bob.insert(5, "bread, ")
print(ann.text(), "|", bob.text())
ann.merge(*three)
for change in (two, one, one):
    bob.merge(*change)
print(ann.text(), "|", bob.text())
print(ann.letters == bob.letters, len(ann.letters), len(ann.text()))
```

```text output
('ann', 0) Letter(char='t', parent=None, side='right')
('ann', 1) Letter(char='e', parent=('ann', 0), side='right')
milk, salt | tea, bread, salt
milk, bread, salt | milk, bread, salt
True 22 17
```

### Rules

- A name is a tuple `(str, int)`, and the numbers of a copy begin at 0: `("ann", 0)`, `("ann", 1)` and so on. Names are compared as Python compares tuples.
- For the first new letter with `place` 0, "the visible letter before it" is `None`. If anything hangs on nothing already, the new letter hangs on the left of the very first letter in `order`.
- A removed letter stays in `letters` forever, and it stays in the tree. It is only not shown.
- Changes can arrive in any order and more than once. A letter can arrive before its parent, and the removal of a letter before the letter. `order` leaves out every letter whose way up to `None` is broken, and it is there as soon as the missing one is.
- All places and counts lie within the visible text. An empty `text` and a `count` of 0 are allowed.
- What `insert` and `delete` return must not change when the copy is changed later, and `merge` does not change its arguments.
- A text can be one long chain with 20,000 letters, so there is no recursion. Writing into it, merging and reading take less than 3 seconds together.

### Hints

<details>
<summary>Hint 1: children first</summary>

Go once over all letters and collect, for each pair of a parent and a side, the list of the names that hang there. If you go over the names in order, each list is sorted by itself.

</details>

<details>
<summary>Hint 2: in the middle, without recursion</summary>

Use a stack. A letter comes off it twice: the first time, its right side, the letter itself and its left side go onto the stack, in this order. What has to be remembered about the letter so that the second time is different?

</details>

<details>
<summary>Hint 3: what is there to merge?</summary>

A letter never changes once it is typed, and a removed one never comes back. So what is the simplest way to join two dictionaries, and two sets, that contain nothing contradictory?

</details>

## Theory

### Why everybody sees the same

A copy is a set of letters and a set of removed names. To merge means to unite these sets. For a union, neither the order nor a repetition makes a difference. So two copies that have heard of the same changes have the same sets. The text is computed from the sets alone, by a rule that does not ask who computes it or what came first. Hence it is the same text.

Data with such a merge are called a *CRDT*, a conflict-free replicated data type. The work is not in the merge. It is in choosing the data so that a union is enough.

### Why a letter lands where it was typed

Say it was typed between the visible letters $a$ and $b$. If $a$ has nothing on its right, the new letter hangs there and is read directly after $a$. If there is something on its right, then the next letter $n$ in the order is the first one that is read there, and so it has nothing on its left. The new letter gets this place. It is read directly before $n$, which is directly after $a$.

And the order of two letters never changes: which one is read first depends only on their ways up to the root, and those are fixed when they are typed.

### Why words do not mix

Ann types "milk" into a gap. Then i hangs on m, l on i and k on l. If Bob types "bread" into the same gap, his b hangs beside her m, and the rest hangs on his b. The two words are two separate branches, and a branch is read completely before the next one begins. If somebody types a word backward, always in front of the last letter, the letters form a chain on the left side, which is one branch as well.

## Explanation

Older methods gave each letter a fraction as its place: between 0.5 and 0.6 there is always 0.55. If two people type a word into the same gap, their fractions can fall between each other, and out comes something like `mbirlekad`. Everybody sees the same mess, so in the narrow sense the method is right. This was described as a problem of its own only in 2019. The tree with two sides is a method from 2023, called Fugue.

The price is the memory. A letter of one byte carries a name, a parent and a side, and removed letters stay. If one were dropped, a letter could still arrive that hangs on it. Real libraries such as Yjs store a word that was typed in one go as a single piece, since its names follow each other. That saves most of the names.

`insert` here computes the whole order for each word. An editor keeps the order in a tree of its own, so that a key press takes a time that grows with the logarithm of the length.

The method of Google Docs is a different one, *operational transformation*: "insert at place 5" is rewritten into "insert at place 8" when it meets another change. It needs less memory, but in practice also a server that puts all changes into one row.

That all copies agree does not mean that the text makes sense. If two people correct the same typing error, the letter is there twice. A program can guarantee the first, and only people can see to the second.

## Afterwards

<details>
<summary>Why does "insert at place 5" not work between copies that change at the same time?</summary>

Place 5 is somewhere else as soon as another copy has a change that this one does not know yet. A letter needs a name, and a neighbor that is known by its name.

</details>

<details>
<summary>Why do changes to a CRDT not need any order?</summary>

Merging is a union of sets. It gives the same result in every order, and also if a change arrives twice.

</details>

<details>
<summary>Why does a removed letter have to be kept?</summary>

Other letters may hang on it, and somebody who has not heard of the removal may still hang a new one on it.

</details>
