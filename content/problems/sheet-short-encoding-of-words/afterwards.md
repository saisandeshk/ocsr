<details>
<summary>A word needs no place of its own if it is the end of another one. How do you ask a trie about ends?</summary>

Insert the words backward. "Is the end of" becomes "is the beginning of", and a word that is a beginning of another has children below its last node.

</details>

<details>
<summary>Why are repeated words taken out first?</summary>

Both copies end at the same leaf, and each would be paid for: `["me", "me"]` would cost 6 instead of 3.

</details>

<details>
<summary>How do you do it without a trie?</summary>

Turn the words around and sort them. A word that begins another one stands right before a word that begins with it, so comparing neighbors is enough.

</details>
