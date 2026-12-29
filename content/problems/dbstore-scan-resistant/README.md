---
name: dbstore-scan-resistant
title: One long report, and the memory is empty (LRU-2)
tags: [databases, storage, caches]
difficulty: Advanced
---

## Statement

A database keeps the pages that it uses in memory, in a fixed number of *frames*. If all are taken, one page has to go. The usual rule removes the page whose last use is the longest ago (LRU). Then somebody starts a report that reads a whole table once. Each of its pages was used a moment ago, so each looks more important than the pages that everybody needs all day. The report pushes them out, and nobody will ever ask for its own pages again.

*LRU-K* asks for more proof. It looks at the $K$-th last use of each page and removes the page for which that is the longest ago. With $K = 2$, a page that was used once has no second last use, and goes first.

There is one more trap. A report reads the 50 rows of a page one after the other, and each of them is a request for the same page. So its page looks popular after all. These requests belong together and should count as *one* use.

Write `hits(requests, frames, k=1, together=0)`. `requests` is a list with the numbers of the pages, in the order in which they are asked for. Request number $t$ (from 0) happens at time $t$. Return a list of booleans: whether each page was in memory when it was asked for. A page that is not there is brought in, and if all frames are taken, one page has to go first:

- A request begins a new use of its page if the page was never asked for before, or if its last request is more than `together` ago. Otherwise it belongs to the use before. A use has the time of the request that began it.
- The page to go is the one whose `k`-th last use has the smallest time. Pages with fewer than `k` uses go before all others.
- If that leaves several, the one of them goes whose last request is the longest ago.

### Example

A hundred pages are asked for all the time, in a random order. There are 120 frames, so they fit. Between these requests, a report reads ten rows from each page of a large table.

```python
rng = np.random.default_rng(0)
requests = []
for step, popular in enumerate(rng.integers(100, size=20_000)):
    requests += [int(popular), 1000 + step // 10]
for k, together in ((1, 0), (2, 0), (2, 10)):
    hit = hits(requests, 120, k, together)
    print(k, together, f"{np.mean(hit[::2]):.1%}")
```

```text output
1 0 92.4%
2 0 85.0%
2 10 99.5%
```

The numbers are for the popular pages alone. Without the third argument, LRU-2 is even worse than LRU: a page of the report has been used ten times within a moment, and so it stays. With it, a popular page hardly ever has to be fetched twice.

### Rules

- The uses of a page are remembered after it has left the memory, for as long as the function runs.
- `k` is at least 1, `frames` at least 1, `together` at least 0. With `k=1` and `together=0` this is LRU.
- The page that is asked for is not in memory when the page to go is chosen, so it cannot be chosen itself.
- `requests` may be empty. It is not changed.
- 40,000 requests with 120 frames should take about a second. To go through all pages in memory whenever one has to go is fast enough. To go through all pages that were ever asked for is not.

### Hints

<details>
<summary>Hint 1: what to keep for each page</summary>

Two things: the times at which its uses began, and the time of its last request. The second one decides whether the next request begins a new use. Only the last `k` times are ever needed.

</details>

<details>
<summary>Hint 2: one key for three rules</summary>

`min(memory, key=...)` can choose the page to go, if the key is a pair. What do you put in the first place for a page that has fewer than `k` uses, so that it comes before all others?

</details>

## Theory

### Why the second last use is a better sign

Take popular pages that are each asked for once in 200 requests on average, and report pages that are asked for once ever. What can one know about a page right after a request? Its last use is 0 requests ago, whatever kind of page it is. LRU cannot tell the two apart until much time has passed, and until then both take a frame.

The time between the *last two* uses is different: about 200 for a popular page, and infinite for the other. It is a small measurement of how often the page is wanted. A third use would measure it better, but it also takes longer to notice that a page is not popular any more. In practice, $K = 2$ has most of the gain.

### Why the memory of old pages is needed

Suppose that a new popular page comes along, and that uses are forgotten when a page leaves the memory. The page is asked for, goes soon because it has one use only, is asked for again, and has one use again. It could never get in. The two numbers for a page that is gone take a few bytes, compared with thousands for the page itself.

## Explanation

The key is `(time of the k-th last use, or -1, time of the last request)`, and the smallest one goes. With `k=1` and `together=0` both are the same number, and that is LRU.

The method is from Elizabeth O'Neil, Patrick O'Neil and Gerhard Weikum, 1993. They also described that requests which belong together have to be counted once. The first versions that people write leave that out, and then wonder why it does not help: rows of one page come one after the other in nearly every query.

A real memory manager cannot search all frames for each page that goes. It keeps the pages in a structure ordered by the key, at the price of a logarithm for each request. That price has led to simpler methods with the same idea. *2Q* puts new pages into a small waiting line, and only those that are asked for again get into the main part. MySQL's InnoDB puts new pages into the middle of its list and not at the front. PostgreSQL gives a scan of a large table 32 frames of its own, which it has to use again and again, so the rest of the memory does not notice it.

## Afterwards

<details>
<summary>Why does a scan of a large table spoil a memory that works with LRU?</summary>

Each page of the scan was used a moment ago, so it counts as more important than all others. It takes the frame of a page that is needed again and again, though nobody will ask for the scanned page a second time.

</details>

<details>
<summary>Which page does LRU-2 remove, and what happens to pages that were used once?</summary>

The one whose second last use is the longest ago. Pages with a single use have none, and are removed before all others.

</details>

<details>
<summary>Why must several requests in a row for the same page count as one use?</summary>

A query that reads the rows of a page one by one asks for the page many times within a moment. That says nothing about whether it will be needed later.

</details>
