<details>
<summary>Why does `goal in s + s` find every rotation?</summary>

A rotation by `i` is `s[i:] + s[:i]`, and that is the piece of `s + s` that begins at `i`.

</details>

<details>
<summary>Which pair shows that the lengths have to be compared as well?</summary>

`"abc"` and `"bc"`: a piece of `"abcabc"`, but no rotation.

</details>

<details>
<summary>A list goes around in a circle. What is the same trick there?</summary>

Walk around twice: `for i in range(2 * n)` with `nums[i % n]`.

</details>
