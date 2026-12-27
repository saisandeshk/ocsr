<details>
<summary>What is true for `dist[i][j]` after the round for `k`?</summary>

It is the length of the shortest way that uses only the nodes `0..k` in between. The next round allows one more node.

</details>

<details>
<summary>Why does the loop over `k` have to be the outer one?</summary>

A step puts together a way to `k` and a way from `k`, and both have to be finished for all smaller nodes. With `k` in an inner loop some of them are not.

</details>

<details>
<summary>When is it the right choice?</summary>

When you need all pairs and there are at most a few hundred nodes, since it takes $n^3$ steps. With few edges, Dijkstra from every node is faster.

</details>
