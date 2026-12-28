<details>
<summary>An occurrence has been found. Where does the search go on so that overlapping ones are counted?</summary>

With the longest end of the pattern that is also its beginning. Setting the match to 0 finds only 2 times `aa` in `aaaa`, and there are 3.

</details>

<details>
<summary>What does Python's `text.count(pattern)` give for `"aaaa"` and `"aa"`, and what does that mean for your tests?</summary>

2, because it counts occurrences that do not overlap. A comparison with a ready function is worth something only if both answer the same question.

</details>
