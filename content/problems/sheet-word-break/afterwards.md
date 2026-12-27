<details>
<summary>What are the smaller questions, and how many are there?</summary>

Whether the first `i` letters can be split, for `i` from 0 to `n`. A recursion that does not remember them may ask the same ones exponentially often.

</details>

<details>
<summary>Which example shows that taking the longest word that fits is wrong?</summary>

`"aaaa"` with the words `"aaa"` and `"aa"`: the longest first leaves one `a`, but `"aa"` twice fits.

</details>

<details>
<summary>What does `s[j:i] in words` cost?</summary>

As many steps as the piece has letters, because it is copied and hashed. A trie goes on letter by letter from one start and needs no copies.

</details>
