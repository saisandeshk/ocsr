<details>
<summary>Which pairs of nodes does the check for a mirror image compare?</summary>

The left child of one with the right child of the other, and the other way around. It is the comparison of two trees with one side crossed, begun with the two halves of the root.

</details>

<details>
<summary>You check whether each level reads the same from both sides. Which tree fools that?</summary>

`[1, 2, 2, None, 3, None, 3]`: the last level is 3, 3, but both hang on the right. The empty places have to be part of the level.

</details>
