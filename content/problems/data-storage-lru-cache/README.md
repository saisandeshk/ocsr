---
name: data-storage-lru-cache
title: Which page has to go? (LRU)
tags: [databases, caching]
difficulty: Intermediate
---

## Statement

A database reads its tables in pages, and reading a page from the disk takes a thousand times longer than finding it in memory. So it keeps some pages in memory, in a *pool* with a fixed number of places. When the pool is full and another page is needed, one has to go. Which one?

A good guess is the page that has not been used for the longest time. This rule is called LRU, for *least recently used*.

Write a class `LruPool`.

- `LruPool(places, load)`: `places` is the largest number of pages that it keeps, at least 1. `load(page)` is a function that reads a page from the disk and returns its content.
- `read(page)` returns the content of the page. If it is in the pool, this is a *hit*, and `load` is not called. If not, it is a *miss*: the page is loaded and kept, and if there is no place left, the page whose last use is the longest ago is thrown out.
- `hits` and `misses` count both cases, beginning with 0.

### Example

At the fourth read, page 1 is still there. When page 4 comes, page 2 has not been used for the longest time and goes, so the last read is a miss again. Below it, four pages are read in a circle, with three places.

```python
pool = LruPool(3, lambda page: f"content of {page}")
for page in [1, 2, 3, 1, 4, 2]:
    pool.read(page)
print(pool.hits, pool.misses)

circle = LruPool(3, lambda page: f"content of {page}")
for page in [1, 2, 3, 4] * 100:
    circle.read(page)
print(circle.hits, circle.misses)
```

```text output
1 5
0 400
```

### Rules

- A hit is a use: it makes the page the most recent one.
- A page is named by anything that can be a key of a dictionary: `7`, `"a"`, `("orders", 7)`.
- The content can be anything, also `None`.
- If `load` raises an error, it goes on to the caller, and the pool keeps all its pages.
- A read takes about the same time in a pool of 10 and of 10,000 places. Do not search through all pages.

### Hints

<details>
<summary>Hint 1: two questions</summary>

Every read asks "is it there?", and some ask "who was used the longest time ago?". For the first, a dictionary is right. For the second, you need the pages in the order of their last use.

</details>

<details>
<summary>Hint 2: a dictionary has an order</summary>

A Python dictionary remembers the order in which its keys were entered. What do you have to do with a page at a hit, so that this order is the order of use?

</details>

<details>
<summary>Hint 3: a dictionary made for this</summary>

`collections.OrderedDict` has one method that moves a key to the end, and another that can take out the first entry. A plain `dict` works too: `next(iter(d))` is its first key.

</details>

## Theory

### Why the past is a good guess

Nobody knows which page will be needed next. The best choice would be the page that is not needed for the longest time *from now on*. This can be computed afterwards, and serves as a yardstick for all rules.

LRU turns it around and looks at the past. That works because the use of pages is not random: whoever reads page 7 now will often read it again soon, and the top pages of an index are read by every query.

### When it is the worst choice

In the second example, four pages go around in a circle, with three places. Whenever a page is needed, it was thrown out exactly one step before, because it had not been used for the longest time. So there is not a single hit in 400 reads. With one place more, there would be 396.

This is no rare case. A query that reads a whole table does exactly that, and on top of it, it pushes everything useful out of the pool.

## Explanation

The dictionary holds the pages in the order of their last use. At a hit, the page moves to the end. The first key is then always the one to go.

A plain `dict` can do the same: take the page out and enter it again, and remove `next(iter(d))`. But CPython leaves a gap where a key was deleted, and the way to the first key leads over all gaps at the front. In a pool of 10,000 places that only has misses, this version took several times as long as the `OrderedDict`.

The page is loaded *before* another one is thrown out. In the other order, an error of the disk would cost a page for nothing.

Inside, an `OrderedDict` is a dictionary and a list in which each entry knows its two neighbors. The dictionary points at the entries, so an entry can be cut out and put to the end in a few steps. In other languages one builds this by hand, and Python's `functools.lru_cache` is made the same way.

Real databases rarely use pure LRU. Changing the order at *every* hit means that all processes queue for the same list. PostgreSQL gives each page a small counter instead, and a pointer that goes round looks for one that has run down to 0. For a scan of a large table, it uses a small ring of 32 pages (256 KB), so that the rest of the pool is left in peace.

## Afterwards

<details>
<summary>Which page does LRU throw out?</summary>

The one whose last use is the longest ago. Being read from the pool counts as a use.

</details>

<details>
<summary>Why is LRU bad for reading a whole table again and again?</summary>

If the table is a little larger than the pool, every page is thrown out shortly before it is needed again. There is not a single hit.

</details>

<details>
<summary>Why do databases avoid exact LRU?</summary>

Every hit would have to change one shared list, and all processes would wait for it. A counter or a bit for each page is nearly as good and much cheaper.

</details>
