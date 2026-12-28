<details>
<summary>Largest less smallest value of a window must not pass a limit. Why may the left end only move to the right?</summary>

A longer window has the same or a larger difference, never a smaller one. What was too wide from some start on stays too wide for every later end.

</details>

<details>
<summary>Why are two deques needed, one that falls and one that rises?</summary>

One tells the largest value of the window, the other the smallest, and the two are in different places. Each forgets a value as soon as a later one is at least as good for its question.

</details>

<details>
<summary>The left end moves by one. Which entries of the deques have to be looked at?</summary>

Only the front of each, because the deques hold positions in rising order. If a front is the place that was left, it goes.

</details>
