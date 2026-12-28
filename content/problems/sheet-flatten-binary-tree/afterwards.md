<details>
<summary>A tree becomes a chain in preorder. Where does the old right side of a node have to be attached?</summary>

To the last node on the right edge of its left side. Everything on the left comes before it in preorder, and the left side then moves to the right as a whole.

</details>

<details>
<summary>The node on that right edge may still have a left child. Why is the order right in the end?</summary>

The walk comes to that node later and does the same there: its left side is put before whatever hangs on its right. Each step repairs one node, and the rest waits.

</details>

<details>
<summary>There is a loop inside a loop. Why does it still take about `n` steps?</summary>

Each right edge is walked once to find its end. After that its nodes are part of the chain and are passed only by the outer loop.

</details>
