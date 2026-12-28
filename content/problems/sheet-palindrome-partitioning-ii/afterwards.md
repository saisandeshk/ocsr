<details>
<summary>You cut a string into palindromes with as few cuts as possible. Why is one number per place enough, without a table over pieces?</summary>

Look at the last piece: before it stands a shorter beginning that has its best number already. The rest is the question which pieces that end here are palindromes.

</details>

<details>
<summary>Why does `cuts[0]` hold -1?</summary>

The first piece needs no cut. If the whole beginning is a palindrome, `cuts[0] + 1` gives 0. A strange start value is fine if it makes the general rule true.

</details>
