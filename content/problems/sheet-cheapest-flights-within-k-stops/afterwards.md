<details>
<summary>Why does Dijkstra's method in its usual form go wrong here?</summary>

It keeps only the cheapest way to each city. A dearer way with fewer flights may be the one that can still go on.

</details>

<details>
<summary>Every round reads from a copy of the prices. What happens without the copy?</summary>

A price that was made in this round is used again in the same round, and one round chains several flights. With the copy, a round means exactly one more flight.

</details>
