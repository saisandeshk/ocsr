<details>
<summary>A `#` deletes the letter before it. Why does reading from the right save the stack?</summary>

From that side you see the `#` before the letter it deletes, so a number of letters still to skip is enough. Read from the end when a later sign decides about an earlier one.

</details>

<details>
<summary>Which two inputs catch the usual mistakes with backspace?</summary>

`"ab##"`, where two of them follow each other and the numbers to skip add up, and `"a##b"`, where one finds nothing left to delete.

</details>
