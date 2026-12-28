<details>
<summary>You look for all words of a list at every place of a text. When does the walk from one start end?</summary>

When no word goes on with the next letter. Until then every mark on the way is a hit, so `ab` and `aba` are both found in one walk.

</details>

<details>
<summary>What does this cost for long words, and which method avoids it?</summary>

Up to the length of the longest word for each start. Aho-Corasick keeps what the last walk already knows and reads each letter of the text once.

</details>
