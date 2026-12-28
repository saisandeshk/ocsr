<details>
<summary>Preorder alone is not enough to rebuild a tree. Why is it for a search tree?</summary>

The sorted values are its inorder, so you have both orders. In other words: the values say by themselves whether they belong to the left or the right.

</details>

<details>
<summary>The next value in the preorder is larger than the current node. How do you know whether it is its right child or belongs further up?</summary>

By an upper limit that each call receives. A value above it ends the call, and the first ancestor whose limit allows it takes the value.

</details>

<details>
<summary>How do you notice that a list is no preorder of any search tree?</summary>

Once you have gone to the right of a node, no smaller value than that node may follow. `[2, 3, 1]` breaks it. A stack of the open nodes tells which is the last one that you passed.

</details>
