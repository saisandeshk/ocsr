<details>
<summary>A `*` stands for any number of letters. Which two cases are enough in the table?</summary>

It stands for nothing, then the pattern goes on without it, or it takes one more letter and stays. Repeating the second case covers every length.

</details>

<details>
<summary>What stands in the row for the empty text?</summary>

Yes as long as the pattern has only stars from its start, then no. Without this row `"*"` would not match the empty text, and `"**a"` would match nothing.

</details>

<details>
<summary>How do you do it with almost no memory?</summary>

Remember only the last star and the place in the text where it began to match. When something does not fit, go back there and let the star take one more letter. Earlier stars need no second try.

</details>
