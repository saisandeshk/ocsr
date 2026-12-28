<details>
<summary>Nodes are sorted into two chains. Why must the second chain be ended with `None` before you join them?</summary>

Its last node still points to its old neighbor, and that one may stand in the first chain now. The result would run in a circle.

</details>

<details>
<summary>Partitioning an array in place loses the order within the groups. Why does a linked list keep it?</summary>

A node is moved by changing one pointer, and it goes to the end of its chain. In an array a value has to swap places with another one, which is thrown somewhere else.

</details>

<details>
<summary>How do you use this step to sort a linked list?</summary>

Three chains, for smaller, equal and larger than a pivot. Sort the first and the last in the same way and join the three. That is quicksort without random access.

</details>
