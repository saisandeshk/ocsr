<details>
<summary>Counting `(` and `)` from the left finds the longest valid piece only if a second walk comes from the right. Which string shows it?</summary>

`"(()"`: from the left the two counts are never equal, because one `(` too many stands in front. From the right it is the other bracket that may be too many, and the piece of length 2 is found.

</details>

<details>
<summary>From the left the closing brackets are suddenly more than the opening ones. Why can both counts start again at 0?</summary>

No valid piece can contain this `)`, since nothing in front of it is left to open it. So every other piece lies before it or behind it.

</details>

<details>
<summary>You solve it with a stack of positions instead. What has to be at the bottom?</summary>

The position right before the current piece: -1 at first, later that of the last `)` without a partner. The length after each match is the distance to the entry then on top.

</details>
