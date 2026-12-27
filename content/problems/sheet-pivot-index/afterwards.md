<details>
<summary>The sum on the right is never added up. Where does it come from?</summary>

From the total: `total - left - x`. One pass for the total and one for the walk take the place of a sum for every index.

</details>

<details>
<summary>Which index is returned for `[0, 0, 0]`, and what decides that?</summary>

0, the leftmost that works, because the loop returns at the first hit. A loop that keeps the last hit would give 2.

</details>
