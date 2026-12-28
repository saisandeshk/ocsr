<details>
<summary>You count the shortest paths while Dijkstra's method runs. What happens at a shorter way to a node, and what at an equally long one?</summary>

At a shorter one the count is replaced by that of the node you come from. At an equal one that count is added.

</details>

<details>
<summary>Why must every road take at least 1?</summary>

A node passes on its count when it comes off the heap, so the count must be complete by then. Over a road with time 0 another node at the same distance could still add to it.

</details>

<details>
<summary>There are two roads of the same length between the same two places. How many paths is that?</summary>

Two. The solution goes through the list of roads, so each counts. A solution that keeps one best road per pair would lose one: ask what makes two paths different.

</details>
