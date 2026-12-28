<details>
<summary>Why is merge sort the natural choice for a linked list?</summary>

It reads from front to back and needs no jump to an index. Merging only changes pointers, so it takes no second array, which it needs for a Python list.

</details>

<details>
<summary>The search for the middle starts with `fast = head.next`. What happens with `fast = head` when two nodes are left?</summary>

The slow pointer ends on the second one, and nothing is behind it. The first half is again the same two nodes, and the recursion never ends. Check that each part is smaller than the whole.

</details>

<details>
<summary>How do you sort a linked list without the memory of a recursion?</summary>

From the bottom up: merge runs of 1, then of 2, 4, 8 nodes, until one run is left. The order of the merges changes, their number does not.

</details>
