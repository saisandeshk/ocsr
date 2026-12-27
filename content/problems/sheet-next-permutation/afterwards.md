<details>
<summary>Why does the search begin at the right, and what does it look for?</summary>

A tail that falls from left to right is already its own last arrangement. The first value that is smaller than its right neighbor is the last place where something larger can stand.

</details>

<details>
<summary>After the swap the tail is reversed and not sorted. Why is that enough?</summary>

It still falls after the swap, because the value that went in fits exactly at its place. Reversed it rises, which is its smallest arrangement, and that takes `n` steps instead of $n \log n$.

</details>

<details>
<summary>With repeated values, is it `a[i] >= a[i + 1]` or `a[i] > a[i + 1]` that the search walks past?</summary>

`>=`. Swapping equal neighbors gives nothing new, so the search has to pass them. For the same reason the partner has to be strictly larger than `a[i]`.

</details>
