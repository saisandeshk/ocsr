<details>
<summary>Asteroids fly to the right or to the left. Which two neighbors can meet at all?</summary>

One that flies right, with one behind it in the list that flies left. So only a newcomer to the left disturbs the stack, and only while a right one is on top.

</details>

<details>
<summary>What does the stack look like after every step, and why is that enough?</summary>

First those to the left, then those to the right. Among them nobody meets any more, so the state is settled until the next one comes.

</details>

<details>
<summary>One asteroid can destroy several, and at last be destroyed itself. How do you write that without losing a case?</summary>

A loop that goes on as long as the newcomer lives and has an opponent. It has three outcomes: the top goes, both go, the newcomer goes. Try `[3, 2, -5]`, `[8, -8]` and `[10, 2, -5]`.

</details>
