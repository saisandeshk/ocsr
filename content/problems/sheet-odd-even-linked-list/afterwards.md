<details>
<summary>Two pointers pull a list apart into odd and even places. Which one does the loop condition watch, and why?</summary>

The one in front, `even`. If it exists and has a next node, both can take their step. Watch the pointer that reaches the end first.

</details>

<details>
<summary>Why is `even_head` stored before the loop?</summary>

The end of the odd chain has to be joined to the first even node, and by then `even` stands at the end of its chain. No node of the odd chain points there any more.

</details>

<details>
<summary>Here no pointer has to be set to `None` at the end. Why not?</summary>

The two chains take turns, so the last step gives `even.next` whatever follows the last odd node, and that is `None`. When nodes are sorted by value instead, a chain may end in the middle, and you have to cut.

</details>
