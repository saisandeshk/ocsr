<details>
<summary>A pattern may contain `.` for any letter. What changes in the walk through the trie?</summary>

At a `.` you try every child and are content with one that succeeds. The walk becomes a search that can branch, and in the worst case it sees the whole trie.

</details>

<details>
<summary>After `add bad`, why must `search ba` say no?</summary>

The walk ends at a node, but no word ends there. The mark at the end decides, and it is asked when the pattern is used up, not before.

</details>

<details>
<summary>A pattern and the word it matches have the same length. How would you do it with dictionaries only?</summary>

Group the words by their length and compare the pattern with each of the right length. Fine for few words, but every search reads the whole group, while the trie drops wrong beginnings at once.

</details>
