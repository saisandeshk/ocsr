<details>
<summary>The fast pointer has reached the end. Where is the slow one, and why?</summary>

In the middle, because it made half as many steps. With an even number of nodes this loop stops at the second of the two middle ones.

</details>

<details>
<summary>How do you stop at the first of the two, and when do you need that one?</summary>

Start with `fast = head.next`. You need it when you cut a list into halves, because the first half has to end there.

</details>
