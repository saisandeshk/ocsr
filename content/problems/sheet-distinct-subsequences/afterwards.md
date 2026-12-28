<details>
<summary>You count how often `t` can be picked out of `s`. What happens at a letter of `s` that equals `t[j]`?</summary>

It may be used for that place or not, so both numbers are added: the ways to spell `t` up to there without this letter, and the ways to spell one letter less before it.

</details>

<details>
<summary>Why does the inner loop run from the back? Give the smallest example that shows it.</summary>

For `s = "a"` and `t = "aa"`, going up uses the same `a` for both places and counts 1 instead of 0. It is the rule of the knapsack where each item exists once.

</details>
