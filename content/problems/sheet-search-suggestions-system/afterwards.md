<details>
<summary>After each letter you show the first three words with that beginning. Why does a sorted list do here, without a trie?</summary>

Words with the same beginning stand side by side, in the wanted order. A binary search finds the first, and the next two are right behind it.

</details>

<details>
<summary>The three words behind the found place may not fit. When, and what do you do?</summary>

When fewer than three have this beginning, or none. The search only says where they would stand, so each one still has to be tested.

</details>

<details>
<summary>What do you know about the place for `mou` when you have the one for `mo`?</summary>

It is not further left, because the longer beginning is a part of the same block. So each search may begin where the last one ended.

</details>
