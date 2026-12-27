<details>
<summary>Why one search along a trie, and not one for every word?</summary>

Words with the same beginning share their path. And when the letters so far begin no word at all, the search turns back for all of them at once.

</details>

<details>
<summary>How can the search become faster while it runs?</summary>

Take the mark away from a word that was found, and remove nodes that lead to no other word. The trie shrinks, and the search looks only for what is missing.

</details>
