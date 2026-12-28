<details>
<summary>In Prim's method, what does `best[v]` mean, and how does it differ from the distance in Dijkstra's?</summary>

The cost of the cheapest edge from `v` to any point already in the tree. Dijkstra's holds the length of the whole way from the start. In the code the difference is one sum.

</details>

<details>
<summary>Why not connect each point with its nearest one?</summary>

That may leave separate groups. With `(0, 0)`, `(0, 1)`, `(10, 0)` and `(10, 1)` you get two pairs that do not know of each other.

</details>

<details>
<summary>Every point can be joined to every other. Why is there no heap here?</summary>

There are $n^2/2$ edges, and the plain version looks at each of them about once. A heap would add a factor of $\log n$. It pays when a graph has few edges.

</details>
