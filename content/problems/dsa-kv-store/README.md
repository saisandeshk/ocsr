---
name: dsa-kv-store
title: Values that expire
tags: [databases, caching, heaps]
difficulty: Intermediate
---

## Statement

A code that is sent to a phone is valid for five minutes, and a login for a day. After that, it should be gone, and its memory should be free again. Stores such as Redis have this built in: a value gets a number of seconds to live. Most of these values are never read again after they have expired. So it is not enough to look at the clock when somebody asks for one. The store has to find the expired ones by itself, without looking through all the others.

Write a class `Store`.

- `Store(clock)`: `clock()` returns the time in seconds. It is the only clock that the store uses.
- `set(key, value, seconds=None)` stores a value under a text. After `seconds` it expires. With `None`, it stays forever.
- `get(key, default=None)` returns the value, or `default` if there is none, or none any more.
- `len(store)` is the number of values that have not expired.

### Example

```python
now = 0
store = Store(lambda: now)
store.set("code", 4711, seconds=300)
store.set("name", "Ana")
now = 299
print(store.get("code"), len(store))
now = 300
print(store.get("code"), len(store))
```

```text output
4711 2
None 1
```

### Rules

- A value that was set at time $t$ expires at $t + \text{seconds}$. At exactly this time, it is gone.
- A new `set` for the same key replaces everything, the value and its end. The old end no longer counts.
- With each call of `set`, `get` or `len`, the store lets go of all values that have expired, whatever their key is.
- A call does not look at all the values that are still alive.
- `seconds` is larger than 0, and the clock never goes backward.

### Hints

<details>
<summary>Hint 1: who is next?</summary>

There is only one question: which value expires first? If that one is still alive, all others are as well. Which structure always has the smallest entry at hand?

</details>

<details>
<summary>Hint 2: two structures</summary>

The dictionary finds the value for a key. A heap (`heapq`) of pairs `(end, key)` finds the next end. Before each call, take entries off the heap as long as their time is over.

</details>

<details>
<summary>Hint 3: the heap remembers too much</summary>

The key `code` is set for 300 seconds, and shortly afterward again for 300. Now there are two entries in the heap. What happens when the first one comes up? How can you see that it is out of date?

</details>

## Theory

### What a call costs

Each `set` puts at most one entry into the heap, and each entry is taken out once. Both take about $\log_2 n$ steps for $n$ entries. So however many values expire at once, every `set` has already paid for the end of its value.

Taking an entry out of the *middle* of a heap would mean searching for it. That is why the outdated entry stays, and is recognized when it comes to the top. This is called *lazy deletion*. It is right if one compares the end in the heap with the end that the dictionary knows. If they differ, a later `set` has changed it.

## Explanation

If you check the time only in `get`, all answers are right, and the memory still fills up with codes that nobody ever asks for. It is a leak that no test of the answers can find.

There is a catch in the heap. A key that is set a million times for a day each leaves a million entries behind. A large store would clean up its heap when more than half of the entries are out of date.

Redis does it without a heap. It checks a value when it is asked for, and about ten times per second it takes a random sample of the keys with an end. If many of them have expired, it goes on at once with the next sample. That saves the memory for the heap. In return, a part of the expired values stays for a while.

When many values are set at the same moment for the same time, they also expire at the same moment. If they were a cache, all requests go to the database at once. So one adds some chance to the seconds, for example 300 plus or minus 30.

Another question is what to do if the memory is full before the values have expired. Then one of them [has to go](data-storage-lru-cache).

## Afterwards

<details>
<summary>Why is it not enough to check the time when a value is read?</summary>

Values that nobody reads again would stay in memory forever.

</details>

<details>
<summary>How do you find expired values without looking at all of them?</summary>

With a heap that is ordered by the end. If the entry at the top is still alive, all are.

</details>

<details>
<summary>What is lazy deletion in a heap?</summary>

An outdated entry is not searched for and removed. It stays until it comes to the top, and is then recognized and thrown away.

</details>
