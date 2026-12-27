<details>
<summary>When can a window be turned into one letter? Say it with its length and one count.</summary>

When `length - count <= k`, where `count` belongs to its most frequent letter. All other letters have to be changed.

</details>

<details>
<summary>`max_count` is never made smaller when the window moves on. Why is the answer still right?</summary>

A window longer than the best so far needs a letter that appears more often than ever before. Until that happens the window only slides, and its length stays that of the best one found.

</details>
