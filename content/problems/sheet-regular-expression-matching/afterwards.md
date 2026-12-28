<details>
<summary>In `a*` the star means "any number of the sign before it". What does the table do with it?</summary>

Either none, then the pair `a*` is skipped, two places back in the pattern. Or one more, if the letter fits, and then the pair stays in use for the next letter.

</details>

<details>
<summary>Why does it fail to let a star take as many letters as it can? Give an example.</summary>

`"aaa"` with `a*a`: the star takes all three, and nothing is left for the last `a`. Either you try the shorter ways too, or you keep all of them at once in a table.

</details>

<details>
<summary>How does this star differ from the one in file names, as in `*.txt`?</summary>

There it stands by itself for any text. Here it belongs to the sign before it, so "any text" is written `.*`.

</details>
