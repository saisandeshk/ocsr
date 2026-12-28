<details>
<summary>`1 + min(depth(left), depth(right))` looks like the depth of the nearest leaf. For which tree is it wrong?</summary>

For a root with a single leaf below it: the empty side counts as 0, and the result is 1 instead of 2. An empty side is not a leaf, so only sides that exist may be asked.

</details>

<details>
<summary>Why does a walk level by level suit the smallest depth better than recursion, but not the largest?</summary>

It can stop at the first leaf it meets, and nothing below is read. For the largest depth every node has to be seen in either way.

</details>
