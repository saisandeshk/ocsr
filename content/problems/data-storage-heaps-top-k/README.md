---
name: data-storage-heaps-top-k
title: "A heap is built in one pass (heapify, and the largest k)"
tags: [data-structures, heap]
difficulty: Intermediate
---

## Statement

The hundred largest values out of a billion: nobody would sort a billion values for that. A *heap* keeps the smallest of its values at hand, and one can swap it for another in a few steps. So a heap of a hundred values goes along the billion, and throws out its smallest whenever something larger comes by.

A heap is a list `h` in which no value is larger than its children. The children of the place `i` are at `2 * i + 1` and `2 * i + 2`, if there are such places. So the smallest value stands at place 0.

Write three functions, without `heapq` and without sorting whole lists.

- `sift_down(h, i)` repairs a heap in which only the value at place `i` may be too large: as long as one of its children is smaller, it changes places with the *smaller* child, and goes on from there. It changes `h` and returns how many times it has swapped.
- `heapify(h)` makes a heap of any list, in place, and returns the number of all swaps. Call `sift_down` for each place that has children, beginning with the last one and ending with place 0.
- `largest(stream, k)` returns the `k` largest values of something that can be gone through only once, in descending order. It never keeps more than `k` values.

### Example

```python
h = [9, 4, 8, 1, 7, 2, 3]
print(heapify(h), h)

n = 100_000
falling = list(range(n, 0, -1))
print("swaps for", n, "values in the worst order:", heapify(falling))
print(largest((i * 7919 % 10_007 for i in range(10_007)), 5))
```

```text output
4 [1, 4, 2, 9, 7, 8, 3]
swaps for 100000 values in the worst order: 99990
[10006, 10005, 10004, 10003, 10002]
```

### Rules

- If both children are equal, it is the left one.
- `largest` returns fewer values if there are fewer, and an empty list for `k = 0`. Equal values can occur several times.
- For the last step in `largest`, putting `k` values into order, you may use `sorted`.

### Hints

<details>
<summary>Hint 1: which places have children?</summary>

Place `i` has a child if `2 * i + 1 < len(h)`. The last such place is `len(h) // 2 - 1`.

</details>

<details>
<summary>Hint 2: one comparison for most values</summary>

Once the heap has `k` values, a new one is of interest only if it is larger than `h[0]`. Then it takes that place, and `sift_down(h, 0)` puts it where it belongs.

</details>

## Theory

### Why building is cheap

One can build a heap by putting in one value after the other, each at the end, and letting it rise. In the worst case each of them rises to the top, and that makes nearly $n \log_2 n$ swaps: 1.5 million for 100,000 values.

From the back, it is different. Half of all places have no children, and nothing is to be done for them. A quarter can sink by one level, an eighth by two, and only the very first by all 16. Together that is

$$\frac n4 \cdot 1 + \frac n8 \cdot 2 + \frac n{16} \cdot 3 + \dots \; = \; n$$

So a heap is built with fewer than $n$ swaps, whatever the order was. In the example, it is a little less than 100,000.

### The largest with the smallest at the top

For the largest values one needs a heap with the *smallest* at the top, which sounds wrong at first. But the question that comes up a billion times is: "is this one better than the worst of my hundred?" And the worst one stands at place 0.

With values in a random order, most of them fail this first comparison. The heap changes about $k \ln(n / k)$ times: for a hundred out of a billion, some 1,600 times.

## Explanation

`heapq.heapify` does the same thing as here, and `heapq.nlargest(k, stream)` is `largest`. If `k` is close to `n`, sorting is faster, since it goes through memory in order, and a heap jumps.

The frequent mistake in `sift_down` is to swap with the first child that is smaller, and not with the smaller one of the two. Then the other child, which is smaller still, stands below a larger value.

For large arrays of numbers there is `np.partition`, which finds the largest `k` without any heap. It needs all values at once. The heap needs only `k`, and so it works on a stream that never ends.

## Afterwards

<details>
<summary>How do you find the hundred largest of a billion values that come one after another?</summary>

With a heap of a hundred values that has the smallest at its top. A new value is compared with that one, and takes its place if it is larger.

</details>

<details>
<summary>Why does it take fewer than n swaps to turn a list into a heap?</summary>

One begins at the back. Most places are near the bottom and can sink only a little. Few are near the top and can sink far.

</details>
