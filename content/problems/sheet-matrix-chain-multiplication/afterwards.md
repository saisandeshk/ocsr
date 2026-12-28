<details>
<summary>You put brackets into a chain of matrices. Which question splits the task into two independent ones?</summary>

Which multiplication comes last? Before it, the left and the right part have each become one matrix, and how that happened no longer matters.

</details>

<details>
<summary>Why not always do the cheapest multiplication first?</summary>

It can leave expensive shapes behind. For the sizes 1, 1, 2, 1 that costs 2 + 2 = 4 when you begin at the left, and 3 when you begin at the right.

</details>

<details>
<summary>Why do the indices in the table name the borders between matrices and not the matrices?</summary>

A part from border `i` to border `j` is a matrix of size `dims[i]` by `dims[j]`. The shapes can be read off directly, and splitting at `k` uses the same border on both sides.

</details>
