---
name: pg-hot-chain
title: An update that no index hears of (HOT)
tags: [databases, storage, postgresql]
difficulty: Advanced
---

## Statement

In PostgreSQL, a change writes a new version of the whole row to another place. An index says for each key at which place the row is. So a table with five indexes would need five new index entries for each new version, even if only a counter was changed that is in no index. PostgreSQL avoids this if the new version fits on the *same page*. The indexes go on pointing at the old place, and from there one follows a chain of versions. Such an update is called *heap-only tuple*, or HOT.

It works only as long as the page has room. So dead versions have to be cleared away often, without asking the indexes. That is the interesting part: the place that the indexes know has to stay valid, though the version there is long gone.

A page is given as a list of *slots*, numbered from 0. In a slot there is one of four things:

- `Row(value, since, until, next)`: a version. A reader at time $t$ sees it if `since` $\le t$ and, unless `until` is `None`, $t <$ `until`. `next` is the slot of the version after it, or `None`.
- `Redirect(to)`: no version, only the number of another slot.
- `DEAD`: nothing, but an index may still point here.
- `FREE`: nothing, and nobody points here.

Write a class `Page` with `Page(room)`. Its attribute `slots` is a list that is empty at first. The page holds at most `room` *rows*. The other three kinds need hardly any space and do not count.

- `insert(value, now)` puts a new row into the first free slot, or behind the last one, and returns the number. Without room it returns `None`. This number is what the indexes know, the *root* of the row.
- `read(root, t)` returns the value that a reader at time `t` sees, or `None`.
- `update(root, value, now, oldest)` ends the newest version at `now`, puts the new one into the first free slot (or behind the last one), and links them. If there is no room, it first calls `prune(oldest)`. If there still is none, it returns `False` and leaves everything as it is after that. Otherwise it returns `True`.
- `delete(root, now)` ends the newest version.
- `prune(oldest)` clears all versions with an `until` that is at most `oldest`. No reader is before `oldest`. In each chain:
    - the slot of the root becomes a `Redirect` to the first version that stays, if this is not in the root itself;
    - if no version stays, the root becomes `DEAD`;
    - all other slots that have lost their version, or are no longer needed, become `FREE`.

### Example

A page with room for three rows. The indexes know slot 0 for the counter, and slot 1 for a second row.

```python
page = Page(3)
a, b = page.insert(10, now=1), page.insert(70, now=1)
page.update(a, 11, now=2, oldest=2)
page.update(a, 12, now=3, oldest=3)
print(*page.slots, sep="\n")
print(page.read(a, 3), page.update(a, 13, now=4, oldest=2))
for i in range(1000):
    page.update(a, i, now=5 + i, oldest=5 + i)
print(page.read(a, 2000), len(page.slots))
```

```text output
Redirect(to=2)
Row(value=70, since=1, until=None, next=None)
Row(value=11, since=2, until=3, next=3)
Row(value=12, since=3, until=None, next=None)
12 False
999 4
```

The second update found the page full, so the version 10 was cleared away, and its slot leads on to slot 2. The update at time 4 finds no room, because somebody still reads at time 2. Without old readers, a thousand updates get along with four slots, and slot 0 always leads to the newest version.

### Rules

- `root` is always a number that `insert` has returned. Times never go backward.
- The root of a row that was deleted and cleared is `DEAD`. `read` returns `None` for it. It is never used again by this class, because an index may still point there. `update` and `delete` are only called for rows that exist.
- A row whose newest version is still in the root needs no redirect.
- In a chain, the versions are in the order of time. So those that can go are always at the beginning.
- A `Redirect` always leads directly to a row, never to another `Redirect`.

### Hints

<details>
<summary>Hint 1: which slots are roots?</summary>

In `prune`, each chain has to be entered at its root, not in the middle. You can remember the roots in `insert`. Or you can see them: they are the slots that no other slot points at.

</details>

<details>
<summary>Hint 2: walk first, change later</summary>

Collect the numbers of all slots of a chain, from the root to the end, with a `Redirect` at the beginning if there is one. Then find the first of them whose version stays. Everything before it goes, and only the root is special.

</details>

<details>
<summary>Hint 3: after clearing, the chain looks different</summary>

`update` looks for the newest version of the row. If it calls `prune` in between, the place that you found before may still be right. But is the *free slot* that you looked for?

</details>

## Explanation

The trick is a level in between. An index does not point at a row but at a slot, and a slot can change what it leads to. So a page can be tidied up by anyone who has it at hand, in a few microseconds. No index has to be looked at.

Why does the root become `DEAD`, and not `FREE`, when the row is gone? The indexes still have entries with this number. If a new row were put there, a search for the old key would find it, and that would be a wrong answer. Only the large cleaner, `VACUUM`, goes through all indexes, removes the entries, and then frees the slot. For the slots in the middle of a chain this is not necessary, since no index has ever known them.

Two conditions make an update HOT. No indexed column may change, or the entries in the indexes would be wrong. And the new version has to fit on the page. The first depends on the design of the tables: one index more, on a column that changes often, turns all these updates into expensive ones. For the second there is a setting, `fillfactor`. With a value of 90, one tenth of each page is left empty by inserts, as a room for versions.

The example shows what a long transaction does here. As long as somebody might read an old version, nothing can be cleared, and [the same reader](pg-vacuum-horizon) who stops the large cleaner also makes the updates more expensive.

Since version 16, PostgreSQL also allows such updates if the column is only in a *BRIN* index, because such an index does not point at single rows.

## Afterwards

<details>
<summary>Which two conditions must hold so that an update needs no new index entries in PostgreSQL?</summary>

No indexed column has changed, and the new version fits on the same page as the old one.

</details>

<details>
<summary>How does an index lookup find the current version after ten such updates?</summary>

The entry leads to the first slot of the chain. There is an old version or a redirect. From there one follows the links on the same page to the version that one is allowed to see.

</details>

<details>
<summary>Why may the first slot of a deleted row not be used again at once?</summary>

Entries in the indexes still point at it. They would lead to a row that has nothing to do with their key. The slot becomes free after these entries have been removed.

</details>
