<details>
<summary>What does each of the two searches do?</summary>

The first writes down the order in which nodes are finished. The second starts from the last finished one and follows the arrows backwards, and each of its runs finds exactly one component.

</details>

<details>
<summary>Why does the second search go backwards?</summary>

A component stays the same when all its arrows are turned. The arrows that led out of it lead in now, so the search can leave it only towards components that were found before.

</details>
