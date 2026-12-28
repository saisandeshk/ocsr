<details>
<summary>Steps may be diagonal. What does that change in the search for the shortest path?</summary>

Only the list of neighbors, from 4 to 8. Every step still counts 1, so the first time you take the last cell out of the queue is by a shortest path.

</details>

<details>
<summary>You may break through up to `k` blocked cells. What is a node of the search now?</summary>

The cell together with the number of breaks that are left. The same cell with more breaks left is a different situation. When a rule depends on the past, put that part of the past into the node.

</details>

<details>
<summary>A step onto a blocked cell costs 1, and one onto an open cell costs 0. Which search fits?</summary>

One with a queue that is open at both ends: steps for 0 go to the front, steps for 1 to the back. It gives the order of Dijkstra's method without a heap.

</details>
