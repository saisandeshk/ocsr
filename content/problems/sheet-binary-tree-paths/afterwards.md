<details>
<summary>One list `path` is shared by all calls. Which line keeps it right, and where does it stand?</summary>

`path.pop()` at the end of the call, after both children. Each call leaves the list as it found it. A `return` before that line would leave a value behind.

</details>

<details>
<summary>You could hand down the string `path + "->" + value` instead. What changes?</summary>

Every call gets a string of its own, so nothing has to be taken back. The price is a new copy at every node, also at those that are no leaf.

</details>
