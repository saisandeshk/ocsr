<details>
<summary>What are the nodes and the edges, and why does breadth-first search find the shortest chain?</summary>

The words, with an edge between two that differ in one letter. All edges count the same, so the first time you meet the end you have come by a shortest way.

</details>

<details>
<summary>How do you find the neighbors of a word without comparing it with all the others?</summary>

With patterns such as `h*t`, which lead to all words that fit. A word of `m` letters has `m` patterns, and the lists are made once.

</details>

<details>
<summary>The list of words is very long. How can the search see fewer of them?</summary>

Search from both ends, and always extend the smaller side. Two searches of half the depth usually meet far fewer words than one of the full depth.

</details>
