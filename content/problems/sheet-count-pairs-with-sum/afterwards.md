<details>
<summary>Why does the loop look up `target - x` before it adds `x` to the counts?</summary>

So that a value never makes a pair with itself. With `nums = [2]` and `target = 4`, adding first would count position 0 twice. Looking up first, the counts hold exactly the earlier positions, and each pair is counted once, at its right end.

</details>

<details>
<summary>Why do you count the values, instead of keeping a set of them?</summary>

Equal values at different positions make different pairs. `[1, 1, 1]` with target 2 has three of them: the second 1 finds one partner, the third finds two.

</details>
