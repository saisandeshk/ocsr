<details>
<summary>You put brackets into a chain of matrices. Which question splits the task into two independent ones?</summary>

Which multiplication comes last? Before it, the left and the right part have each become one matrix, and how that happened no longer matters.

</details>

<details>
<summary>Why not always do the cheapest multiplication first?</summary>

It can leave expensive shapes behind. For the sizes 1, 1, 3, 2 the cheapest first costs 3 + 6 = 9, and the other order 6 + 2 = 8.

</details>

<details>
<summary>Why do the indices in the table name the borders between matrices and not the matrices?</summary>

A part from border `i` to border `j` is a matrix of size `dims[i]` by `dims[j]`. The shapes can be read off directly, and splitting at `k` uses the same border on both sides.

</details>
