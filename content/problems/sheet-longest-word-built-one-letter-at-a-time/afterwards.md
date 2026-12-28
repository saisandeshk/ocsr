<details>
<summary>Every beginning of a word has to be in the list. Which single question is enough when you go from short to long words?</summary>

Whether the word without its last letter can be built. That word has already been checked in the same way, so the rest needs no second look.

</details>

<details>
<summary>Why is it not enough that the word without its last letter is in the list?</summary>

It must be buildable itself. In `["ab", "abc"]` the `a` is missing, so neither counts. Ask the set of good words, not the set of all words.

</details>
