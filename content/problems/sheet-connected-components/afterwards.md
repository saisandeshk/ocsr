<details>
<summary>How do you count the parts of a graph with union-find, without a search at the end?</summary>

Begin with `n` parts and take one away each time an edge joins two different ones. That also gives the number after every single edge.

</details>

<details>
<summary>A node has no edge at all. Does it count, and where can it get lost?</summary>

It is a part of its own. It gets lost when you build the list of nodes from the edges, so the loop must run over all `n` numbers.

</details>

<details>
<summary>The edges get a direction. What does "can reach each other" mean then?</summary>

There has to be a way in both directions. Then one search from each node is not enough, and you look for strongly connected components with two searches.

</details>
