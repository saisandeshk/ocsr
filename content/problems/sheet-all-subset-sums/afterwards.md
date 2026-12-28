<details>
<summary>You have the sums of all subsets of some numbers, and one more number `x` comes. What is the new list?</summary>

The old list, and the old list with `x` added to each entry: every subset stays without `x` or takes it. The same step counts subsets with a given sum.

</details>

<details>
<summary>In the list of all subset sums only the different values matter, and they stay small. What do you keep instead of the list?</summary>

A set, or one flag for each possible sum. It then grows only up to the number of different sums, however many subsets there are. That is what makes the knapsack table possible.

</details>

<details>
<summary>Each round sorts a list that is twice as long. Why is there no factor of $\log n$ in the cost?</summary>

The old sums are sorted, and so are the same sums shifted by `x`. Python's sort finds the two sorted parts and merges them in one pass.

</details>
