<details>
<summary>You sort the letters of a string with `key=lambda ch: -counts[ch]`. What may go wrong for letters with equal counts?</summary>

They are not kept together: `"abab"` stays `"abab"`. The letter itself has to be the second part of the key, or you sort the different letters and repeat each one.

</details>

<details>
<summary>Why is it better to sort the different letters than the whole string?</summary>

There are at most 62 of them here, whatever the length of the text. The rest is one pass for counting and one for writing.

</details>
