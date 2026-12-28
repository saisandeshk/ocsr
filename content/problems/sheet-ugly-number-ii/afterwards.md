<details>
<summary>Every ugly number except 1 is an earlier one times 2, 3 or 5. Which picture makes this a merge?</summary>

Three sorted lists: all ugly numbers times 2, times 3, times 5. The next number is the smallest of the three in front, and each list has its own pointer.

</details>

<details>
<summary>Why are there three `if` and no `elif` when the pointers move on?</summary>

A number such as 6 is in front of two lists, as 2 times 3 and as 3 times 2. Both have to move, or the 6 appears twice.

</details>

<details>
<summary>You could test every whole number for its prime factors. Why is making the numbers so much better than testing them?</summary>

Ugly numbers become rare, and nearly every test says no. If the wanted things are rare and can be built from each other, build them.

</details>
