---
name: dbstore-page-splits
title: Random keys leave a third of the index empty (page splits)
tags: [databases, storage, indexes, trees]
difficulty: Intermediate
---

## Statement

Every table has a primary key, and somebody has to choose it: a number that counts up, or a random one, like a UUID, that any machine can make without asking. Both are unique. But the index of the table is a B+ tree, whose lowest level is a row of pages with the keys in order. A new key has to go into the page where it belongs, and when that page is full, it is split in two. So the *order* in which the keys arrive decides how full the pages are and how many of them have to be written.

Look at the lowest level alone: a list of pages, each a sorted list of keys. All keys of a page are smaller than all keys of the next one. Write two functions.

`build(keys, room, append=True)` inserts the keys one after the other and returns the list of the pages. `room` is how many keys fit into a page. For each key:

1. It belongs into the last page whose first key is smaller than it. If there is none, it belongs into the first page.
2. If the page has fewer than `room` keys, it goes in there.
3. If the page is full, it is split. The `room + 1` keys, in order, are divided: the lower `(room + 1) // 2` stay, and the others go into a new page right behind it.
4. With `append=True` there is an exception to 3. If the key is larger than all keys in the whole index, the full page stays as it is, and the new page gets only the new key.

`touched(pages, keys)` returns how many different pages new keys would go into, by step 1, if they arrived now and no page were split. These pages have to be written.

### Example

An index with 50,000 keys and 100 of them in a page. Then 1,000 more come.

```python
n = 50_000
rng = np.random.default_rng(0)
shuffled = rng.permutation(n + 1000).tolist()
rising = list(range(n + 1000))
for name, keys, append in (
    ("rising, plain", rising, False),
    ("rising", rising, True),
    ("random", shuffled, True),
):
    pages = build(keys[:n], 100, append)
    full = n / (100 * len(pages))
    print(f"{name:14} {len(pages):5} {full:.1%} {touched(pages, keys[n:]):4}")
```

```text output
rising, plain    999 50.1%    1
rising           500 100.0%    1
random           722 69.3%  525
```

Rising keys fill every page, and a thousand new ones go into a single place. Random keys leave nearly a third of the space empty, and the same thousand rows change most of the index.

### Rules

- The keys are all different. They can be compared with `<`, and nothing else is known of them.
- Without keys there are no pages: `build([], room)` is `[]`. `touched` gets at least one page.
- `room` is at least 2.
- 50,000 keys must take less than a second or two. So the right page has to be found without looking at all pages.
- The arguments are not changed.

### Hints

<details>
<summary>Hint 1: find the page</summary>

Keep a second list with the first key of each page. It is sorted, so `bisect.bisect` finds the place. When does the first key of a page change?

</details>

<details>
<summary>Hint 2: insert first, and look afterwards</summary>

Put the key into its page with `bisect.insort`, even if it is one too many. If the page is too long now, cut it. If the new key is the last one of the last page, the cut is at another place.

</details>

## Theory

### Why 69 %

With random keys, a page is chosen in proportion to the number of keys that it has: it covers so much of the range. Let $n(x)$ say how many pages are filled to the share $x$, between $\frac12$ and 1. The number of keys grows by a factor, all $n(x)$ grow by the same factor, and each page moves to the right with a speed that is proportional to $x$. In balance this means

$$n(x) = -\frac{d}{dx}\bigl(x\, n(x)\bigr) \quad\Rightarrow\quad n(x) = \frac{c}{x^2}$$

There are more pages that are half full than nearly full ones, since a page with few keys waits longer for the next one. The mean is

$$\frac{\int_{1/2}^{1} x \cdot \frac{c}{x^2}\, dx}{\int_{1/2}^{1} \frac{c}{x^2}\, dx} = \frac{c \ln 2}{c} = 0.693$$

It does not depend on the size of a page.

### Why the plain split is bad for rising keys

Every new key goes to the last page. When that is split in the middle, its left half never gets a key again. All pages but the last stay half full. PostgreSQL leaves the old page 90 % full in this case, and keeps the rest for keys that come late.

## Explanation

The page is found with `bisect` in the list of first keys. In a real tree, the levels above do the same: they hold the first keys, and the first keys of those.

A frequent mistake is to forget that a key smaller than all others goes into the first page and becomes its first key, so that the list of first keys has to be changed too. Falling keys then end up in the wrong order.

The empty third costs memory. The other number in the example is usually worse. A page of 8,192 bytes is written because of one new entry of some 20 bytes, and after each checkpoint PostgreSQL also puts the whole page into its log at the first change. As long as the index fits into memory, one notices little. When it does not, each random key needs a page from the disk, and the speed drops within days.

So one uses numbers that count up, or identifiers that begin with the time, such as UUID version 7. They are nearly in order, and any machine can still make them alone. They have a price of their own: whoever sees one knows when the row was made, and all inserts want the same last page at the same moment.

## Afterwards

<details>
<summary>How full are the pages of a B+ tree after many random inserts, and after rising ones?</summary>

About 69 % (the logarithm of 2) with random keys. With rising keys and a plain split in the middle it is 50 %. Databases treat the last page in a special way, and reach 90 to 100 %.

</details>

<details>
<summary>Why are random primary keys expensive when the index is larger than the memory?</summary>

Each new key goes into some page anywhere in the index. It has to be read from the disk first and written later, for a single entry. Rising keys all go into the last page, which is in memory.

</details>
