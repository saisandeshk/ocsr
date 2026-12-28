<details>
<summary>After each letter of a stream you ask whether one of many words ends here. What does one state of the automaton stand for?</summary>

For the longest end of the stream that is the beginning of some word. When the next letter does not fit, you go to the next shorter end that is one.

</details>

<details>
<summary>The word `bc` stands inside the word `abcd`. How does the automaton notice it while it is on its way through `abcd`?</summary>

At `abc` the link for the next shorter end leads to `bc`. A state also counts as a hit when a word ends at any place along these links.

</details>

<details>
<summary>The words are at most ten letters long. Which simpler method is good enough?</summary>

A trie of the reversed words. After each letter walk back through the last letters of the stream, at most ten steps, until a word ends or no word goes on.

</details>
