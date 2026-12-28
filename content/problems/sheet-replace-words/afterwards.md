<details>
<summary>A word should be replaced by its shortest root. Why may the walk through the trie stop at the first mark?</summary>

The walk meets shorter prefixes first. For the longest root you would go on to the end and remember the last mark you passed.

</details>

<details>
<summary>Which roots can you leave out of the trie from the start?</summary>

Those that begin with another root, such as `cattle` beside `cat`. The walk never gets that far. The gain is memory, not a different answer.

</details>
