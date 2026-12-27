<details>
<summary>In the middle of the loop the list has three parts. What is true for each?</summary>

`a[0..i]` holds values up to the pivot, `a[i+1..j-1]` larger ones, and `a[j..]` has not been looked at. The last swap puts the pivot between the first two, and there it stays when the list is sorted.

</details>

<details>
<summary>For which lists does quicksort become slow when the last value is the pivot, and what helps?</summary>

For a sorted list, and for one of equal values: everything goes to one side, each level takes away one value, and the total grows like $n^2$. A random pivot helps in the first case. In the second you need a part of its own for the values equal to the pivot.

</details>
