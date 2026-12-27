<details>
<summary>Three ways to the `k` smallest of `n` values: sort all, keep a heap of `k`, quickselect. When is each the right one?</summary>

Sort, $n \log n$, when you need the order anyway or `n` is small. A heap of size `k`, $n \log k$, when the values come one by one or do not fit into memory. Quickselect, about `n` steps on average, when the whole list is there and the order of the answer does not matter.

</details>

<details>
<summary>To keep the `k` smallest, is it a min-heap or a max-heap, and why?</summary>

A max-heap. The value to compare with, and to throw out, is the largest of the `k` that you hold. With `heapq` you push the negated values, or use `heappush_max` from Python 3.14 on.

</details>
