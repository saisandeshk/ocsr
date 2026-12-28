<details>
<summary>Within a large palindrome you come to a new center. What do you know without comparing letters?</summary>

The left half mirrors the right one, so the palindrome around the mirrored center holds here as well, but only up to the border of the large one. Behind it you have to compare.

</details>

<details>
<summary>There is a loop inside a loop. Why does it take only about `n` steps?</summary>

Every successful comparison moves the right border on, and that border never goes back. Many fast methods have such a border. Look for the number that only grows.

</details>
