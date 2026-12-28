<details>
<summary>A slow and a fast pointer look for a cycle. Why does the loop ask for `fast` and for `fast.next`?</summary>

The fast one takes two steps at once. With an odd number of nodes it stops on the last one, with an even number it falls off the end, and `None` has no `next`.

</details>

<details>
<summary>Why is the comparison `slow is fast` and not `slow.val == fast.val`?</summary>

Different nodes may hold the same value. A cycle means that you come back to the same node.

</details>

<details>
<summary>You may use a set of visited nodes. What does it tell you that the two pointers do not tell at once?</summary>

Where the cycle begins: it is the first node that you meet again. The price is memory for every node.

</details>
