<details>
<summary>You have a list in which neighbors differ in one bit. How do you make the list for one bit more, and why is the second half reversed?</summary>

The old list, then the old list backward with the new bit set. At the seam the same old code stands twice, so only the new bit differs. Without the reversal the seam changes several bits.

</details>

<details>
<summary>In the Gray code `i ^ (i >> 1)`, which bit changes from step `i` to step `i + 1`?</summary>

The one at the lowest 1 of `i + 1`. The same number tells which disk moves at that step in the tower of Hanoi, and which entries a Fenwick tree visits.

</details>
