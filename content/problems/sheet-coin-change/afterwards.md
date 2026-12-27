<details>
<summary>Which coins show that always taking the largest one fails?</summary>

`[1, 3, 4]` with the amount 6: 4 + 1 + 1 are three coins, 3 + 3 are two.

</details>

<details>
<summary>What is `best[a]`, and in which order do you fill the list?</summary>

The fewest coins that make `a`. It reads only smaller amounts, so it is filled from small to large.

</details>

<details>
<summary>Why does an amount that cannot be paid hold infinity and not -1?</summary>

The minimum passes over infinity by itself. A -1 would win every comparison, so it is put in only at the very end.

</details>
