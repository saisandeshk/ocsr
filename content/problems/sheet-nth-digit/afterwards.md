<details>
<summary>You look for the `n`-th digit in `123456789101112...`. How do you get there without writing the string?</summary>

Skip whole blocks: 9 digits of numbers with one digit, 180 with two, 2700 with three. In the right block a division gives the number and the remainder the digit.

</details>

<details>
<summary>Why `(n - 1) // length` and not `n // length`?</summary>

The digits are counted from 1, but the numbers of a block from 0. The last digit of a number would otherwise belong to the next one. Test the edges: 9, 10, 189 and 190.

</details>
