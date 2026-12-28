<details>
<summary>What does one shift of insertion sort change about the order of the list?</summary>

It removes exactly one pair that stands the wrong way around. So the number of shifts is the number of such pairs, the inversions, and no sorting is needed to know it.

</details>

<details>
<summary>For which lists is insertion sort quicker than merge sort, although it can take $n^2$ steps?</summary>

For short ones and for nearly sorted ones: it takes about `n` steps plus the number of inversions. That is why Python's sort uses it for short stretches.

</details>

<details>
<summary>The place for the next value can be found by binary search. Why does insertion sort stay slow nevertheless?</summary>

Finding the place takes $\log n$ comparisons then, but all values behind it still have to move by one. Ask which part of the work a trick makes smaller.

</details>
