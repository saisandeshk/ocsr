<details>
<summary>In a triangle of numbers you look for the cheapest way down. Why is it more pleasant to compute from the bottom up?</summary>

Every place has two places below it, so there are no borders. From the top the outer places have only one above, and the answer is the smallest of a whole row.

</details>

<details>
<summary>Why not always step to the smaller of the two numbers below?</summary>

A small number can lead to large ones: in `[[1], [2, 3], [9, 9, 1]]` that costs 12, while going by the 3 costs 5.

</details>

<details>
<summary>One list is overwritten from left to right. Why is nothing lost?</summary>

Place `j` reads `best[j]` and `best[j + 1]`, both still from the row below. Going from right to left would read a value that is already new.

</details>
