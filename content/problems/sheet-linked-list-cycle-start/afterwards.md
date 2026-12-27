<details>
<summary>The two pointers have met. Why do a walk from the head and a walk from the meeting point, step by step, meet where the cycle begins?</summary>

Let the cycle begin `a` steps from the head, and let them meet `b` steps later. The slow one made $a + b$ steps and the fast one twice as many, so $a + b$ is a number of whole rounds. That means `a` steps from the meeting point also end at the beginning of the cycle.

</details>

<details>
<summary>Why does the fast pointer never jump over the slow one?</summary>

Within the cycle the distance between them shrinks by exactly 1 in each round, so it reaches 0.

</details>

<details>
<summary>Where does the same idea help without any linked list?</summary>

Wherever a function leads from one state to the next, as in the search for the one number that repeats in a list, or for a happy number.

</details>
