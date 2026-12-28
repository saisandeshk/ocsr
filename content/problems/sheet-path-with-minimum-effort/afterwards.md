<details>
<summary>The cost of a path is its largest step, not the sum. Why does Dijkstra's method still work?</summary>

It needs only that a path never becomes cheaper when it goes on. A maximum has that property as a sum of positive costs does. So the cell with the smallest cost is final.

</details>

<details>
<summary>How do you find the smallest largest step without a heap of paths?</summary>

Search among the answers: for a given limit, a plain search says whether the end can be reached using only steps up to it. Or join cells with union-find, smallest steps first, until start and end are connected.

</details>
