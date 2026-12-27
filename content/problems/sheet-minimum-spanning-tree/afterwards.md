<details>
<summary>Why may you take the cheapest edge between two parts at once?</summary>

The two sides have to be joined by some edge. A tree that uses another one there can exchange it for this one and does not become dearer.

</details>

<details>
<summary>How do you notice that the graph is not connected?</summary>

Fewer than `n - 1` edges were taken.

</details>

<details>
<summary>What is the other well-known method?</summary>

Prim's: grow one tree, always by the cheapest edge that leaves it. When nearly every pair of nodes has an edge, its version without a heap needs $n^2$ steps, less than sorting all edges.

</details>
