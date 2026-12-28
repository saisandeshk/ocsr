<details>
<summary>To swap `a` and `b` in a linked list you set three pointers. What happens when `b.next = a` comes first?</summary>

The rest of the list is lost, because only `b` pointed to it. `a.next = b.next` then makes `a` point to itself, and the walk never ends. Save or use a pointer before you overwrite it.

</details>

<details>
<summary>Why does the task ask for new pointers and not for swapped values?</summary>

Others may hold on to a node and expect its value to stay, and values can be large. Swapping values only looks the same from the outside.

</details>
