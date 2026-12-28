<details>
<summary>From a sorted linked list you remove repeats, and one of each stays. Why is no extra node in front needed?</summary>

The first node of each value stays, so the head never changes. An extra node pays when the head itself may go.

</details>

<details>
<summary>After a repeat is cut out, `cur` does not move. Which list shows why?</summary>

`1 -> 1 -> 1`. The new neighbor may be a repeat too, so you compare again before you go on.

</details>
