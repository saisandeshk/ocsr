<details>
<summary>How can a trie tell how many words begin with a prefix, without looking below its node?</summary>

Each node counts the words that passed through it when they were inserted. The question then costs only the length of the prefix.

</details>

<details>
<summary>How do you answer the same question with a sorted list?</summary>

Words with the same beginning stand side by side. One binary search finds the first, another the first behind them, and the difference is the count.

</details>

<details>
<summary>You could store every prefix of every word in one dictionary. When is that fine?</summary>

When words are short: a word of 12 letters gives 12 entries. For long words the prefixes together have about $m^2/2$ letters, while a trie stores each letter once.

</details>
