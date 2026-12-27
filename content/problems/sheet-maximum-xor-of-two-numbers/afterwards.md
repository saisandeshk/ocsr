<details>
<summary>Why are the bits decided from the highest one down?</summary>

One bit is worth more than all lower ones together. If it can be 1, it should be, whatever that means for the rest.

</details>

<details>
<summary>How do you check whether a beginning is possible, without trying all pairs?</summary>

`a ^ b == c` is the same as `a ^ c == b`. So for each beginning `p` you look up `p ^ c` in the set of all beginnings.

</details>
