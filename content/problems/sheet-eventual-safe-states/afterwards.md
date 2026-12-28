<details>
<summary>A node is safe if no path from it can run in a circle forever. From which side do you begin?</summary>

From the nodes without outgoing arrows, which are safe. Go against the arrows: a node whose arrows all lead to safe nodes is safe too.

</details>

<details>
<summary>Which nodes are left over in the end, and are they all on a cycle?</summary>

Those from which a cycle can be reached. A node that only leads into a cycle, without being on it, is left as well: in `0 -> 1 -> 2 -> 1` it is the 0.

</details>

<details>
<summary>What does this have in common with taking courses in order?</summary>

It is the same peeling, with all arrows turned: you count outgoing arrows instead of incoming ones. "All that it depends on is done" is the pattern.

</details>
