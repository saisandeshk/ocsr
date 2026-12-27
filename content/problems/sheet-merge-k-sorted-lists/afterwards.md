<details>
<summary>What is in the heap, and how large does it become?</summary>

The front node of each list, so at most `k` entries. Each of the `n` nodes goes in and out once, which makes $n \log k$.

</details>

<details>
<summary>Why does an entry hold the number of its list between the value and the node?</summary>

Tuples are compared from left to right. With equal values Python would go on to compare the nodes, which raises a `TypeError`. The number is different for every entry, so it never gets that far.

</details>
