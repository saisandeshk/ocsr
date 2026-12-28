<details>
<summary>The window shrinks `while left <= right and product >= k`. Which `k` needs the first part?</summary>

`k <= 1`. No product of positive whole numbers is below 1, so even the empty window does not pass, and without the guard `left` runs past the end of the list.

</details>

<details>
<summary>A 0 may appear in a list whose products you watch. What breaks, and what do you do?</summary>

The product becomes 0 and stays there, and dividing by the value that leaves is no longer possible. Treat each 0 as a border and count the runs that contain it by themselves: their product is 0.

</details>

<details>
<summary>A product can be turned into a sum with logarithms. Why does this solution not do that?</summary>

Logarithms are floats, and a product that is exactly `k` may land on either side of the limit. "Strictly less than" needs whole numbers.

</details>
