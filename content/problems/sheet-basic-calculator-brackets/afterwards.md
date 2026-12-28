<details>
<summary>With `+`, `-` and brackets: which two things go on the stack at a `(`?</summary>

The result so far and the sign in front of the bracket. At the `)` the inner result is multiplied by that sign and added to the outer one.

</details>

<details>
<summary>Why does `"-(2+3)"` work without a rule for a minus in front?</summary>

At the minus the number read so far is 0, so 0 is added and the sign is noted. A start value that changes nothing turns the special case into an ordinary one.

</details>
