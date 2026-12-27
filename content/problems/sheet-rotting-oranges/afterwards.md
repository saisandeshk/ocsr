<details>
<summary>"How long until everything is reached", from several places at once. How does the search begin?</summary>

With all of them in the queue. Every cell is then reached at the time given by the nearest of them, as if one node stood in front of them all.

</details>

<details>
<summary>Why breadth-first and not depth-first?</summary>

Breadth-first reaches the cells in the order of their distance, so the first visit happens in the right minute. Depth-first may come by a detour.

</details>

<details>
<summary>Where does this answer go wrong by one?</summary>

After the last orange has rotted, the queue still holds oranges. A loop that only looks at the queue counts one more minute. It has to stop when nothing fresh is left.

</details>
