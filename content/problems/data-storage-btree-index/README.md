---
name: data-storage-btree-index
title: A million keys in three pages (B+tree)
tags: [databases, indexes, trees]
difficulty: Advanced
---

## Statement

An index lies on the disk, in pages of a fixed size, and each page that is read costs time. A [binary search](data-storage-binary-search) over a million sorted keys looks at 20 of them, and most of these looks fall on different pages. A B+tree uses each page better: a page with 100 keys tells which one of 100 pages comes next.

There are two kinds of pages, and both are in the starter.

- A `Leaf` has `keys`, a piece of the sorted list, and `next`, the number of the leaf that follows, or `None` for the last one.
- An `Inner` page has `children`, the numbers of up to `size` pages below, and `keys`, the smallest key under each child.

Write two functions.

- `build(keys, size)` returns the list of all pages. The number of a page is its position in this list. First come the leaves from left to right, filled up with `size` keys each, then the level above, and so on. The last page is the *root*, the only one on its level.
- `between(read, root, low, high)` returns the list of all keys with `low <= key <= high`. `read(number)` fetches a page from the disk. `root` is the number of the root.

### Example

Which keys lie between 10 and 20? The root sends you to page 0, since page 1 begins with 12. From there on, `next` leads the way.

```python
pages = build([3, 5, 8, 12, 15, 21, 30, 34], 3)
for number, page in enumerate(pages):
    print(number, page)

def read(number):
    print("reading page", number)
    return pages[number]

print(between(read, 3, 10, 20))
```

```text output
0 Leaf(keys=[3, 5, 8], next=1)
1 Leaf(keys=[12, 15, 21], next=2)
2 Leaf(keys=[30, 34], next=None)
3 Inner(keys=[3, 12, 30], children=[0, 1, 2])
reading page 3
reading page 0
reading page 1
[12, 15]
```

### Rules

- `keys` is sorted and has no key twice. It is a list or a `range`. Without keys, there is one empty leaf.
- `size` is at least 2. Only the last page of a level may have fewer than `size` entries.
- `between` reads one page of each level on the way down. Then it reads leaf by leaf, and it ends at the latest with the first leaf that has a key above `high`. It gets pages only from `read`, and their numbers can be in any order.
- `low` and `high` need not be keys of the index. If nothing lies between them, the list is empty.
- `bisect` is allowed.

### Hints

<details>
<summary>Hint 1: one level after the other</summary>

Cut the keys into pieces of `size`, and you have the leaves. The next level treats the *pages* below as the first one treated the keys: cut their numbers into pieces of `size`. When is a level the last one?

</details>

<details>
<summary>Hint 2: which child?</summary>

In an inner page with the keys 3, 12 and 30, you are looking for 10. It can only be under the 3, the last key that is not larger. If `low` is smaller than all keys, the answer begins under the first child.

</details>

<details>
<summary>Hint 3: the end</summary>

Among the leaves, there is no more tree. Take what fits, and go on with `next`, until a key shows that everything after it is too large, or there is no next leaf.

</details>

## Theory

### The height

The tree of the example, with its page numbers:

```text
             3: [3 | 12 | 30]
            /       |        \
0: [3 5 8] → 1: [12 15 21] → 2: [30 34]
```

A leaf holds $s$ keys. One level above, a page leads to $s$ leaves, so to $s^2$ keys. With $h$ levels, there is room for $s^h$ keys, and the search reads $h$ pages:

$$h = \lceil \log_s n \rceil$$

For a million keys and $s = 100$, that is 3 pages out of 10,101. With real pages, $s$ is often several hundred, and four levels hold billions of keys.

### Why the leaves are linked

The way down is only needed once. After it, the answer lies side by side in the leaves. With 100 keys per leaf, 5,000 keys take about 50 further pages. Going down again for each key would take 15,000.

The upper levels are small: 101 pages in this tree. They stay in memory nearly all the time, so in practice a search costs one read from the disk.

## Explanation

The number of comparisons is about the same as for a binary search, since one also searches inside of each page. What the tree saves is *reads*. The keys for six or seven halvings in a row lie on the same page.

The first leaf may contain nothing of the answer, as page 0 in the example. The tree sends you to the place where 10 would be, and nobody knows before reading the page whether there is a 10 or an 11 on it.

Real trees leave out the first key of an inner page. "Smaller than 12, to the first child" says enough. They also have to stay in order when keys come and go. A full page is split in two, and the page above gets one more entry. If that one is full, it is split as well, up to the root. So the tree grows at the top, and all leaves stay on the same level.

`build` is what a database does when an index is created for a table that is already full: it sorts all keys and fills the pages from the bottom up. PostgreSQL leaves 10 % of each leaf free, so that the first new keys do not split every page.

## Afterwards

<details>
<summary>Why does a B+tree need so few reads?</summary>

Each page decides between hundreds of children and not between two. The height grows with $\log_s n$, and $s$ is large.

</details>

<details>
<summary>What are the links between the leaves good for?</summary>

For ranges and for sorted output. After one way down, the rest of the answer is read from leaf to leaf.

</details>

<details>
<summary>What happens if a key has to go into a full page?</summary>

The page is split into two halves, and the page above gets an entry for the new one. If the root is split, the tree gets one level more.

</details>
