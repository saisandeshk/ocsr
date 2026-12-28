<details>
<summary>Every cell wants to know its distance to the nearest 0. Why does the search begin at the zeros and not at the cells?</summary>

One search from all zeros together reaches every cell once, at its smallest distance. A search from each cell would read the same area again and again.

</details>

<details>
<summary>How do you do it without a queue, with two passes over the grid?</summary>

First from the top left, each cell taking 1 more than the smaller of its upper and left neighbor, then from the bottom right with the other two. After both passes every direction has been heard.

</details>
