<details>
<summary>What is true for the front of the list after `i` passes of selection sort?</summary>

The first `i` places hold the `i` smallest values in their final order, and nobody touches them again. If you need only the `k` smallest, stop after `k` passes.

</details>

<details>
<summary>Selection sort is not stable. Which list with two equal values shows it?</summary>

`2a, 2b, 1`: the first swap brings the 1 to the front and throws `2a` behind `2b`. The swap over a distance is what breaks the order.

</details>

<details>
<summary>What does selection sort do less often than insertion sort?</summary>

Write. It makes at most `n - 1` swaps, whatever the list looks like, while insertion sort may move values about $n^2/4$ times on average. It pays only where writing is expensive.

</details>
