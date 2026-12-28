<details>
<summary>Each digit stands for three or four letters, and you want all words for a number. What does one level of the recursion decide?</summary>

The letter for one digit. Its depth is the place in the number, and the choices there do not depend on what was chosen before. That is the plainest form of a search through all combinations.

</details>

<details>
<summary>No digit is given. What does the recursion return without a rule for that, and what does the task want?</summary>

One empty word, because the end is reached at once. The task wants an empty list. For combinations both can be right, so look at what the task says about nothing.

</details>

<details>
<summary>Only real words are wanted, from a long list. How do you avoid making all combinations?</summary>

Walk through a trie of the list at the same time, and turn back where no word goes on. Or turn it around: write each word of the list as digits once, and look the number up.

</details>
