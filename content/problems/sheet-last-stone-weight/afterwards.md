<details>
<summary>"Take the two largest, put back their difference." Which words call for a heap?</summary>

You need the largest again and again, and new values come in between. One sort at the start is not enough: for `[2, 2, 3]` the 1 from the first smash belongs behind the other 2.

</details>

<details>
<summary>You may choose which two stones to smash, and the last one should be as light as possible. Is it still the two heaviest?</summary>

No. For `[2, 2, 2, 3, 3]` that rule leaves 2, but 3 + 3 against 2 + 2 + 2 leaves nothing. It becomes a split into two groups with sums as equal as possible, which a knapsack table solves.

</details>
