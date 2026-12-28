<details>
<summary>An entry of the heap is `(value, i, j)`. What are `i` and `j` for?</summary>

They say from which list the value came and from which place, so you know what to put in next. The heap must hold the smallest unread value of each list, no more.

</details>

<details>
<summary>A file is far larger than the memory. How does this merge help to sort it?</summary>

Sort pieces that fit, write each to disk, and merge them. While merging you need only the next few values of each piece. That is how databases sort.

</details>

<details>
<summary>In which case is an empty list among the inputs a problem?</summary>

At the start, when the first value of each list is put into the heap. Skip lists that have none, and lists that end later leave the heap by themselves.

</details>
