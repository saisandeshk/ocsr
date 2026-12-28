---
name: production-inference-simulate-prefix-cache-lru
title: Throw out the right one
tags: [inference, caching, simulation]
difficulty: Intermediate
---

## Statement

A server keeps the caches of prompts that it has seen, so that [the next request with the same beginning](inf-kv-prefix-cache) is faster. The memory is limited. When it is full and something new comes, one entry has to go. Which one?

Most systems throw out the one that has not been used for the longest time (*least recently used*, LRU). Is that good? To judge it, one needs something to compare with. If you knew all future requests, you would throw out the entry that is needed again the latest. Nobody can do better than that, so it shows how much there is to gain.

The cache has room for `capacity` entries of equal size. `requests` lists the names of the prompts in the order in which they are asked for. If the name is in the cache, it is a *hit*. If not, it is stored, and if the cache is full, another entry is thrown out before.

Write two functions that return the number of hits.

- `lru_hits(requests, capacity)` throws out the entry whose last use is the longest ago. A hit counts as a use.
- `best_hits(requests, capacity)` throws out the entry whose next use lies furthest in the future. One that is never used again goes first.

### Example

First a few popular prompts among rare ones, and LRU does as well as anybody could. Then four prompts in turn with room for three: LRU always throws out exactly the one that comes next.

```python
popular = list("abacabdabeabcab")
in_turn = list("abcd" * 4)
for requests in (popular, in_turn):
    hits = (lru_hits(requests, 3), best_hits(requests, 3))
    print(len(requests), hits)
```

```text output
15 (9, 9)
16 (0, 8)
```

### Rules

- `capacity` is at least 1. The cache is empty at the beginning, and `requests` can be empty.
- Every new name is stored, even if it is never asked for again.
- `requests` is not changed.

### Hints

<details>
<summary>Hint 1: an order for LRU</summary>

Keep the names in the order of their last use. What happens to a name at a hit, and at which end does the next victim stand? A `dict` keeps the order in which its keys were added.

</details>

<details>
<summary>Hint 2: looking ahead</summary>

At a miss with a full cache, look for each stored name at its next place in the rest of the list. Which value is larger than every place, for a name that does not come again?

</details>

## Theory

### Why the furthest next use is best

Suppose the best possible plan throws out $x$ at some point, while $y$ is needed later than $x$. Change the plan: throw out $y$ instead, and go on as before with the two exchanged. Until $x$ is asked for, nothing is different. Then the old plan has a miss and the new one a hit. When $y$ is asked for later, the new plan has a miss at most where the old one had one before. So the change never costs anything. The rule is called after Belady, who published it in 1966.

### When LRU works

LRU takes the past as a guess for the future: what was used lately will be used again soon. For prompts this is mostly true, because a chat goes on, and an application sends the same instructions again and again. It fails when many entries are used in turn and there is room for almost all of them. Then the oldest entry is always the next one.

## Explanation

In `lru_hits`, a hit takes the name out of the dictionary and puts it in again at the end. If one forgets this, the entry that was *stored* first goes, and not the one that was *used* the longest ago. This other rule is called FIFO, and the most popular prompt falls victim to it regularly.

Looking for the next use in the rest of the list takes time in proportion to its length. For long lists, one computes the next place of every request once, from the end to the beginning.

Real servers throw out blocks and not whole prompts. They begin at the end of a text, since a block without the blocks before it is of no use. And blocks that some conversation is using right now can never go.

Comparing a rule with the best possible one is a good habit everywhere. If LRU has 60% hits and the best plan 62%, there is no point in looking for a better rule. Then only more memory helps.

## Afterwards

<details>
<summary>Which entry does LRU throw out?</summary>

The one whose last use is the longest ago.

</details>

<details>
<summary>Which rule would be the best for a cache, if one knew the future?</summary>

Throw out the entry whose next use lies furthest in the future.

</details>

<details>
<summary>What is this rule good for, although nobody knows the future?</summary>

It gives the largest number of hits that any rule could reach with recorded requests. So it tells whether a better rule is worth looking for.

</details>
