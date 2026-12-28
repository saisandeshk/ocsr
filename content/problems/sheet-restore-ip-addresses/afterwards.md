<details>
<summary>Digits should be cut into four parts of one to three digits. How do you see early that a branch cannot work?</summary>

By what is left: with `r` parts to come there must be between `r` and `3r` digits. For a string of 14 digits the search ends before it begins.

</details>

<details>
<summary>Which two rules for a part are often forgotten?</summary>

At most 255, and no zero in front, except for the part `0` itself. Try `"0000"` and `"010010"`, which has the answers `0.10.0.10` and `0.100.1.0`.

</details>
