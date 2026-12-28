<details>
<summary>You look for the longest run of ones and update the best result only when a 0 ends a run. Which list breaks that?</summary>

`[1, 1]`: the last run is never ended, and the answer stays 0. Update at every 1, or once more behind the loop.

</details>

<details>
<summary>What does the counter hold after each value, and where else does this pattern help?</summary>

The length of the run of ones that ends exactly here. "The best one that ends here", with the best of all these beside it, also finds the largest sum of a run and the longest rising stretch.

</details>

<details>
<summary>The list is cut into two parts, and each is read by itself. What does each part have to report so that you can find the longest run of the whole?</summary>

Its best run, the run at its beginning, the run at its end, and its length. The run at the end of the left part and the one at the beginning of the right part may be one.

</details>
