<details>
<summary>Two linked lists share their tail. Each pointer walks its own list and then the other one. Why do they meet at the first shared node?</summary>

Before that node, one walks `a + c + b` steps and the other `b + c + a`, where `c` is the shared part. Changing lists removes the difference in length.

</details>

<details>
<summary>The lists do not meet. Why does the walk end nevertheless?</summary>

Both pointers step onto `None` after `m + n` nodes at the same moment, and `None is None`. If a pointer jumped from the last node right to the other list, without stopping at `None`, it would go around forever.

</details>

<details>
<summary>What is the difference between two lists that meet and two that end with the same values?</summary>

In the first case both chains contain the very same nodes, so a change shows in both. That is why nodes are compared with `is`.

</details>
