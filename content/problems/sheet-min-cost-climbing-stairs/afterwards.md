<details>
<summary>You pay to leave a stair. What does `best(i)` mean, and why does the loop go up to `len(cost)`?</summary>

The lowest cost to stand on stair `i`, before you pay for it. The top is one step behind the last stair, so it has the index `len(cost)`. Say in one sentence what an entry means, and such borders settle themselves.

</details>

<details>
<summary>You may begin on stair 0 or 1. Where does that stand in the solution?</summary>

Both begin with the cost 0. A free choice at the start is nothing but several entries that begin with 0.

</details>
