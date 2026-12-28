<details>
<summary>You need the sum of the minimum over all runs of a list. What do you ask instead of going through the runs?</summary>

For each value, in how many runs it is the minimum. If it holds for `a` starts and `b` ends, that is `a * b` runs. Turning "for each run its value" into "for each value its runs" helps with many sums.

</details>

<details>
<summary>Why does one side stop at a smaller value and the other at a smaller or equal one?</summary>

So that each run with equal minimums counts once. For `[2, 2]` the right sum is 6. Stopping only at smaller values on both sides gives 8, stopping at equal ones on both sides gives 4.

</details>

<details>
<summary>How do you get the sum of maximum less minimum over all runs?</summary>

Two separate sums, one for the maxima and one for the minima, and their difference. The sum over all runs may be split, so each part is counted by itself.

</details>
