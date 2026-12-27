<details>
<summary>Which bits are left when you AND all numbers from `left` to `right`?</summary>

Those of the front part that `left` and `right` have in common. At the first bit where they differ, the range passes from `…0111` to `…1000`, and these two clear that bit and all below it.

</details>

<details>
<summary>How do you find that front part?</summary>

Shift both to the right until they are equal, then shift back. `(left ^ right).bit_length()` gives the number of places at once.

</details>
