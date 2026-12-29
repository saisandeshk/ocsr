---
name: hwsec-cache-partition
title: What the neighbor sees in the cache (partitioning)
tags: [security, side channels, caches]
difficulty: Advanced
---

## Statement

Two programs that may not read each other's memory run on the same processor, and share its cache. When one of them loads something, it pushes out something of the other. The other notices, because its own data suddenly take longer to come. It does not see *what* was loaded, only *where* in the cache. This can be enough: if the program looks something up in a table at a secret place, the place in the cache is a part of the secret.

You build a cache in which that can be measured, and one in which it cannot happen.

The cache has `sets` sets, and each holds up to `ways` lines. An address belongs to the line `address // width`, and the line to the set `line % sets`. Each program has a memory of its own, so the same address of two programs means two different lines.

- `Cache(sets, ways, width, parts=None)` is an empty cache. Without `parts`, all programs share the lines of each set. With it, such as `{"eve": 2, "bank": 6}`, a program may have at most so many lines in each set, and only its own lines make room for it.
- `room(who)` returns how many lines this program can have in one set.
- `access(who, address)` returns whether the line was in the cache. Afterwards it is there. If there is no room for it, the line that was not used for the longest time goes: among all lines of the set, or with `parts` among those of this program.
- `watch(cache, run)` is what the neighbor `"eve"` does. She fills the cache: for each `way` from 0 to `room("eve")` $-\,1$ and each set `s` she accesses the address `(way * sets + s) * width`. Then `run()` is called, in which the other program works. Then she accesses the same addresses in the same order. Return the set numbers in which at least one of them was gone, as a sorted tuple.
- `leaked_bits(observations)` gets what was observed for each value of a secret, one entry for each, all equally likely. It returns how many bits an observation says about the secret:

$$-\sum_o p_o \log_2 p_o,$$

where $p_o$ is the share of the entries that are equal to $o$.

### Example

The bank uses a table with 256 numbers of 4 bytes, at a place that is one secret byte. The third version reads one number from every line of the table, whatever the byte is.

```python
def look_up(cache, secret):
    cache.access("bank", 4 * secret)

def read_all(cache, secret):
    for line in range(16):
        cache.access("bank", 64 * line + 4 * (secret % 16))

for parts, use in (
    (None, look_up),
    ({"eve": 2, "bank": 6}, look_up),
    (None, read_all),
):
    seen = []
    for secret in range(256):
        cache = Cache(sets=64, ways=8, width=64, parts=parts)
        seen.append(watch(cache, lambda: use(cache, secret)))
    print(seen[0], seen[255][-3:], leaked_bits(seen))
```

```text output
(0,) (15,) 4.0
() () 0.0
(0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15) (13, 14, 15) 0.0
```

A single look-up gives away 4 of the 8 bits.

### Rules

- An access to a line that is in the cache makes it the most recently used one.
- With `parts`, only programs that are named there use the cache, and each may have at least one line. The parts of a set together are never more than `ways`.
- Observations are tuples, or anything else that can be the key of a dictionary. There is at least one. The result is a `float`.

### Hints

<details>
<summary>Hint 1: who competes with whom?</summary>

With `parts`, each program has a small cache of its own. So the only difference between the two kinds is which lines stand together in one list: those of a set, or those of a set and a program.

</details>

<details>
<summary>Hint 2: two programs, one address</summary>

A line is known by its program *and* its number. If you remember only the number, Eve and the bank find each other's data.

</details>

<details>
<summary>Hint 3: the longest unused line</summary>

A dictionary keeps the order in which its keys were put in. Take the line out if it is there, and put it in at the end. The one to go is `next(iter(lines))`.

</details>

## Theory

### Why the formula gives the bits

Before Eve looks, a secret that has $n$ equally likely values holds $\log_2 n$ bits. An observation $o$ leaves the values that lead to it, and there are $p_o\, n$ of them. They hold $\log_2 (p_o\, n)$ bits. The difference is $-\log_2 p_o$, and its mean over all observations is the formula. This is true because the same secret always leads to the same observation. With noise, one would have to subtract what the noise makes up.

### Why it is 4 bits here

A line of 64 bytes holds 16 of the numbers. So the table has $256 / 16 = 16$ lines, and each lies in another set. Eve learns the line, $\log_2 16 = 4$ bits, and never which number in it was used. That is only half of the byte. But a cipher makes many look-ups that depend on the same key in different ways, and the halves add up to the whole.

## Explanation

Three remedies are in the example, or close to it.

The *partition* takes away the shared thing. Whatever the bank does, no line of Eve goes. The price is that both have less cache, also when the other one sleeps. Intel's processors for servers have a means to divide the last cache like this, made for speed and not for secrecy. In the example, Eve still shares the time on the processor and the way to the memory, and both can speak as well.

The *program that touches everything* needs no help from the hardware. It has to read each line, for each look-up. It is the software's part of the contract, and [constant time](hwsec-constant-time) goes further: there, each *number* is read, since on some processors even the place inside a line can be noticed.

And one can do without the table. This is what processors with their own instructions for AES do.

It is tempting to add noise, or to make the clock less exact. That makes each observation worse and does not make it zero. Whoever can repeat it takes the mean.

In 2018 it was found that processors also load what they need only in a branch that is never really taken. The result is thrown away, but the line stays in the cache. This is how Spectre works, and the last step is the one that you have built here.

## Afterwards

<details>
<summary>How can a program learn something about another one if it cannot read its memory?</summary>

Both share the cache. It fills the cache with its own data, lets the other one run, and sees from the time which of its lines were pushed out.

</details>

<details>
<summary>A table of 256 numbers of 4 bytes, and lines of 64 bytes: how much does one look-up give away?</summary>

The line, one of 16, so 4 of the 8 bits. The place inside the line stays hidden.

</details>

<details>
<summary>Name two ways to stop this leak.</summary>

Divide the cache, so that no program pushes out lines of another. Or write the program so that it touches the same lines for every secret.

</details>
