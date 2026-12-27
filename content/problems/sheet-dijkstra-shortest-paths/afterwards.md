<details>
<summary>Why is a distance final when its node comes off the heap for the first time?</summary>

Every other way to it leads through nodes that are at least as far away, and with no negative edges it can only become longer from there.

</details>

<details>
<summary>What is `if d > dist[u]: continue` for?</summary>

A node is pushed again whenever a shorter way to it is found. Its older entries stay in the heap and are skipped when they come up.

</details>

<details>
<summary>Which edges break it, and what do you use then?</summary>

Negative ones, because a node that is done could still get a shorter way. Bellman-Ford allows them.

</details>
