<details>
<summary>The longest beginning of `s` that is also its end: how do you find the next shorter ones?</summary>

Ask the same question about the one you found. For `"ababab"` that gives `abab`, then `ab`. So the values of the prefix function form a chain with all of them.

</details>

<details>
<summary>Beginning and end may overlap. What does an answer longer than half of the string tell you?</summary>

The string repeats itself: moved by `n - length` places it fits onto itself. In `"ababab"` that is 2, the length of the block.

</details>
