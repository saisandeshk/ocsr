<details>
<summary>You split `"/a//b/./../"` at the slashes. Which pieces come out that are not names?</summary>

Empty ones, from the front, the end and double slashes, and `.` and `..`. A name such as `...` is ordinary, so compare whole pieces and not single dots.

</details>

<details>
<summary>The path may be relative, such as `"../a/../../b"`. What changes for `..`?</summary>

It can no longer be dropped when nothing is left to go back from. If the stack is empty or has `..` on top, it has to be kept: the result is `../../b`.

</details>
