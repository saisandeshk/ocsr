<details>
<summary>A new value goes into a search tree. Why is there exactly one place for it as a leaf?</summary>

The search for it ends at one empty place, and every comparison on the way there was forced. Any other place would contradict one of them.

</details>

<details>
<summary>The same values are inserted in a different order. What changes, and which order is the worst?</summary>

The shape changes, not the sorted order. Sorted input makes a chain, because each value goes to the end of the right edge.

</details>

<details>
<summary>Equal values may appear. What do you have to settle?</summary>

On which side they go, always the same one, or a count in the node. A search and a deletion have to follow the same rule.

</details>
