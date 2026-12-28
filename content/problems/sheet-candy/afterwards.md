<details>
<summary>A child with a higher rating than a neighbor gets more. How do you handle left and right neighbors separately?</summary>

One pass from the left gives each child what the left neighbor demands, one from the right what the right neighbor demands. The larger of the two numbers satisfies both, and less is not possible.

</details>

<details>
<summary>The child at the top of a hill belongs to two slopes. How much does it get?</summary>

One more than the length of the longer slope. That is the correction in the solution with counters: as soon as the way down is longer than the way up, the top needs one more.

</details>

<details>
<summary>Two neighbors have the same rating. What follows from that?</summary>

Nothing at all, so one may get 3 and the other 1. For `[1, 2, 2]` the best is 1, 2, 1. A rule about "higher" says nothing about "equal".

</details>
