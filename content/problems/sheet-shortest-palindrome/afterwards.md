<details>
<summary>You may add letters only in front. Which part of the string decides how many?</summary>

The longest palindrome at its beginning can stay. What comes after it has to appear in front, reversed. So you look for a beginning that is a palindrome.

</details>

<details>
<summary>How does the prefix function find the longest palindrome at the beginning of `s`?</summary>

It is a beginning of `s` that is also an end of the reversed `s`. So compute the function for `s + "#" + reversed(s)` and read its last value.

</details>

<details>
<summary>What is the `#` between the two for?</summary>

Without it a match may run across the seam. For `"aaba"` it then becomes longer than allowed, and nothing would be added although `"aaba"` is no palindrome.

</details>
