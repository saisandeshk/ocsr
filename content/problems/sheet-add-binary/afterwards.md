<details>
<summary>The loop that adds two numbers digit by digit runs `while i >= 0 or j >= 0 or carry`. Which input needs the last part?</summary>

`"1"` and `"1"`: both strings are used up, and the carry is still waiting. Without it the result is `"0"`.

</details>

<details>
<summary>Which tasks have the same loop with other digits?</summary>

Adding decimal strings, adding numbers stored in linked lists, adding 1 to a list of digits. `total % base` is written, `total // base` is carried, and a number that is used up counts as 0.

</details>
