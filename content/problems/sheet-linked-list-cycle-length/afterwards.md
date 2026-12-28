<details>
<summary>Slow and fast pointer have met. What do you know about that node, and how do you get the length of the cycle?</summary>

It lies on the cycle. Walk on from it until you are back and count the steps.

</details>

<details>
<summary>You know the length of the cycle. How do you find its first node without the walk from head and meeting point?</summary>

Send one pointer ahead by that length and then move both by single steps. When the second reaches the first node of the cycle, the other has gone around once and stands there too.

</details>

<details>
<summary>Where do you need the length of a cycle outside of lists?</summary>

Where one state leads to the next: the period of a random number generator, or the repeating digits of a fraction. Knowing it, you skip whole rounds with `%` and simulate only the rest.

</details>
