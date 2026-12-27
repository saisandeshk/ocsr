<details>
<summary>After sorting, what is left when you fix the first value?</summary>

Two numbers with a given sum in a sorted list: two ends that move towards each other. That makes about $n^2$ steps, next to which the sort does not count.

</details>

<details>
<summary>How are repeated triples avoided without a set?</summary>

A first value equal to the one before it is skipped, and after a hit both ends move past equal values. Sorting has put equal ones side by side.

</details>

<details>
<summary>The test for the first value looks back: `a[i] == a[i - 1]`. What breaks when it looks ahead, at `a[i + 1]`?</summary>

It skips the triples that use the value twice: `[-1, -1, 2]` gives nothing.

</details>
