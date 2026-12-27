<details>
<summary>You meet a node that was visited before. Why does that not prove a cycle?</summary>

Two paths may lead to the same node, as in `0 -> 1 -> 2` with `0 -> 2`. Only a node on the path you are on closes a cycle. So a node is new, on the path, or done.

</details>

<details>
<summary>What do you know about a node that is done?</summary>

No cycle can be reached from it. You never look at it again, and that makes the whole search linear.

</details>

<details>
<summary>Which other way also gives you an order of the nodes?</summary>

Take away nodes without incoming arrows, again and again. If some are never free, there is a cycle.

</details>
