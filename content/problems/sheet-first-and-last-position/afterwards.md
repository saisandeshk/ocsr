<details>
<summary>Why not find one occurrence and walk to the left and right from it?</summary>

The list may hold nothing but the target, and then the walk reads all of it. Two searches, one for the first value `>= target` and one for the first `> target`, stay at about $2 \log n$ reads.

</details>

<details>
<summary>What do the two results tell you, apart from the positions?</summary>

Their difference is the number of occurrences. When the target is missing they are equal, and say where it would have to be inserted.

</details>
