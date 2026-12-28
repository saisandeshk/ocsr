<details>
<summary>"Two values with a given sum" in a sorted list takes two ends that move inward. How do you do that in a search tree without writing the list?</summary>

With two walks that can pause: one gives the values from the smallest up, the other from the largest down. Each needs only the stack for one path.

</details>

<details>
<summary>Which condition keeps the two walks from using one node twice?</summary>

`lo < hi`. When they meet, all pairs are done. Without it a 4 alone would make 8.

</details>

<details>
<summary>The tree is no search tree. What do you do then?</summary>

Walk through it in any order, with a set of the values seen, and ask for `k - value`. It needs memory for all values, which the order saves here.

</details>
