<details>
<summary>Every string uses up zeros and ones, and both are limited. What becomes of the knapsack table?</summary>

It gets one dimension for each limit: `best[z][o]` is the most strings with at most `z` zeros and `o` ones. Both loops run downward, so that a string is taken once.

</details>

<details>
<summary>Every string counts the same. Why not take the shortest first?</summary>

With 3 zeros and 2 ones and the strings `"01"`, `"11"` and `"000"`, the first one blocks both others. Two limits cannot be put into one order.

</details>
