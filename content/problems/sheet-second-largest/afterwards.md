<details>
<summary>Which list breaks a loop that says `elif x > second: second = x`?</summary>

`[7, 7, 5]`: the second 7 is larger than what `second` holds and takes its place. Values equal to the largest have to be left out: `x < largest`.

</details>

<details>
<summary>Why is `None` a better start than 0 or -1 for "nothing found yet"?</summary>

Every number can be a value of the list, and then it cannot also mean "nothing". With negative values only, a start at 0 is never beaten.

</details>
