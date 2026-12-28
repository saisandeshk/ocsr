<details>
<summary>You look for nodes at distance `k`, and the way may also lead up. What is the tree missing for that, and what does it become?</summary>

A way from a node to its parent. One walk stores all parents, and then the tree is a graph with up to three neighbors for each node.

</details>

<details>
<summary>Why does the search need a set of visited nodes, although a tree has no circles?</summary>

Going up and down again along the same edge would bring you back. In a tree it is also enough to remember the node you came from.

</details>

<details>
<summary>After `k` rounds of the search, where is the answer?</summary>

In the queue: it holds exactly the nodes at distance `k`. Taking out whole rounds saves storing a distance for each node.

</details>
