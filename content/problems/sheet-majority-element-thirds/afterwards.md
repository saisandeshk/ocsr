<details>
<summary>How many values can appear more than a third of the time, and how many more than `n / k` times?</summary>

At most two, and at most `k - 1`: one more would need more places than there are. That is how many candidates the vote has to keep.

</details>

<details>
<summary>What does one step of the vote throw away when it lowers both counters?</summary>

Three different values: the new one and one vote of each candidate. A value with more than a third of all loses at most one of every three, so it keeps more than a third of the rest.

</details>

<details>
<summary>The vote looks for a matching candidate first and for an empty slot second. What goes wrong the other way around?</summary>

One value can take both slots. For `[1, 1, 2, 2, 2]` the second 1 fills the second slot, and the 1 is lost from the result.

</details>
