<details>
<summary>You only want to know whether there is a path. Does it matter whether you search with a stack or a queue?</summary>

No, both reach exactly the same nodes. The queue matters when you ask for the shortest path.

</details>

<details>
<summary>The graph stays the same, and very many pairs are asked. What do you do instead of a search for each?</summary>

Give every node the number of its part once, with one search over all nodes or with union-find. Then a question compares two numbers. If edges are added meanwhile, union-find goes on working.

</details>

<details>
<summary>Why lists of neighbors and not a table with a cell for each pair?</summary>

With 100,000 nodes the table has $10^{10}$ cells, nearly all empty. Lists need memory only for the edges that exist. A table pays in small, dense graphs.

</details>
