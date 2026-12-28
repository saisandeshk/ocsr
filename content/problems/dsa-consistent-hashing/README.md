---
name: dsa-consistent-hashing
beside: dsa-kv-store
title: One more server, and few keys move (consistent hashing)
tags: [system design, hashing]
difficulty: Advanced
---

## Statement

Four servers share the keys of a cache. Which of them has a key? The shortest rule takes a hash of the key and the remainder when it is divided by 4. That works until a fifth server comes. With 5 instead of 4, eight of ten keys belong somewhere else, and for a while almost nothing is found where it is looked for.

*Consistent hashing* puts the keys and the servers on the same circle. A key belongs to the first server that follows it. A new server takes over a piece of the circle, and all other keys stay where they are.

If each server stood at one place, the pieces between them would have very different lengths. So each one stands at many places.

Write a class `Ring`.

- `Ring(places=100)` is an empty circle, on which each server will stand at `places` places.
- `add(server)` puts a server on the circle, at `position(f"{server}#0")`, `position(f"{server}#1")` and so on. `remove(server)` takes it off again.
- `owners(key, copies)` returns a list with the first `copies` *different* servers that follow the key, the nearest one first. The first of them has the key. The others keep the second and the third copy, in case it fails.

`position(text)` is given. It turns a text into a place on the circle, a number from 0 to $2^{64} - 1$, and into the same one each time.

### Example

```python
ring = Ring()
for name in ("north", "south", "east", "west"):
    ring.add(name)
keys = [f"user:{i}" for i in range(10_000)]
before = {key: ring.owners(key, 1)[0] for key in keys}
ring.add("center")
moved = [key for key in keys if ring.owners(key, 1)[0] != before[key]]
print(len(moved), {ring.owners(key, 1)[0] for key in moved})
print(sum(position(key) % 4 != position(key) % 5 for key in keys))
print(ring.owners("user:7", 3))
```

```text output
2055 {'center'}
8035
['center', 'west', 'south']
```

About a fifth of the keys move, all of them to the new server. With the remainder it would be four fifths.

### Rules

- After the last place, the circle begins again with the first one. A place at the very position of the key counts as one that follows.
- If there are fewer servers than `copies`, the list has all of them. On an empty circle, it is empty.
- To add a server that is there already changes nothing, and neither does removing one that is not.
- `owners` must not look at every place on the circle. There may be 30,000 of them.

### Hints

<details>
<summary>Hint 1: find what follows</summary>

Keep one sorted list of pairs `(position, server)`. `bisect.insort` puts a new pair where it belongs. `bisect.bisect_left(circle, (position(key), ""))` is the index of the first place that follows, because an empty text comes before every name.

</details>

<details>
<summary>Hint 2: around the end</summary>

If the key lies behind the last place, that index is the length of the list. With a remainder, `(start + step) % len(circle)`, one walks on at the beginning.

</details>

<details>
<summary>Hint 3: different servers</summary>

The next place on the circle may belong to the same server. A second copy there would be lost together with the first. So walk on until the list has enough names that differ.

</details>

## Theory

### How many places does a server need?

Ten servers and 100,000 keys. How much do the busiest and the quietest server have, compared with the mean?

| places for each | busiest | quietest |
| --- | --- | --- |
| 1 | 3.05 | 0.13 |
| 10 | 1.69 | 0.42 |
| 100 | 1.24 | 0.80 |
| 1,000 | 1.05 | 0.96 |

A server with 100 places has 100 pieces, some long and some short, and their sum is close to what is fair. The differences shrink roughly with the square root of the number of places. The price is a longer list, and a longer list is hardly slower to search: ten times as many places are three or four comparisons more.

A stronger machine can get more places than the others, and has more keys then.

### When a server fails

Its places are taken off, and each of its pieces goes to whoever comes next. Since the pieces lie all over the circle, many servers get a little of its work. With one place for each, a single neighbor would get everything, and might be the next to fail.

## Explanation

The work is in the order: all places in one sorted list, so that a search needs about 15 comparisons for 30,000 places. Everything else follows from the circle.

Look at what `owners` says before and after a failure. If the first server of a list is removed, the second one becomes the first. It has a copy of the key already, so nothing has to be moved before it can answer.

Amazon's Dynamo and Cassandra divide their keys like this, and so do many programs that talk to several memcached servers. There is also a way without a circle: for a key, compute a hash of the key together with the name of *each* server, and take the server with the largest one. It moves equally few keys and needs no list, but it looks at every server for every key. It is called *rendezvous hashing*.

## Afterwards

<details>
<summary>What is wrong with "hash of the key, modulo the number of servers"?</summary>

As soon as the number changes, nearly every key gets another server. From $n$ to $n + 1$ servers, only about one key in $n + 1$ stays. On a circle it is the other way around: only about one in $n + 1$ moves.

</details>

<details>
<summary>Why does each server stand at many places of the circle?</summary>

Then all have about the same share. And when one fails, its keys are spread over many others, and not given to a single neighbor.

</details>

<details>
<summary>Where on the circle do the second and the third copy of a key go?</summary>

To the next *different* servers that follow it. When the first one fails, the key belongs to the second, which has it already.

</details>
