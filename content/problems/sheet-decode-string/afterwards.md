<details>
<summary>In `"3[a2[c]]"`, what has to be remembered at each `[`?</summary>

The number before it, and where its text begins in the output. At the matching `]` both come back, and the last one opened is the first one needed.

</details>

<details>
<summary>Which small thing goes wrong with `"12[a]"`?</summary>

A loop that takes one digit as the number repeats twice. Numbers grow by `num * 10 + digit` until another sign comes, and at the `[` the count is set back to 0.

</details>

<details>
<summary>The decoded text would be gigantic, and only its letter at place `p` is asked. What do you do?</summary>

Compute the lengths only, and then go back from the end. At a repeated block, `p` becomes `p % length` of one copy. Nothing is ever written out.

</details>
