<details>
<summary>Why are `n - 1` rounds enough?</summary>

A shortest path visits no node twice, so it has at most `n - 1` edges. After round `i` every shortest way with at most `i` edges has been found.

</details>

<details>
<summary>One more round still improves a distance. What does that mean?</summary>

A cycle with a negative sum can be reached from the start. Each time around it makes the way shorter, so there is no shortest one.

</details>
