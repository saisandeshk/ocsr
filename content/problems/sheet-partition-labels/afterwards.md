<details>
<summary>Each letter may appear in one part only. Which known task on intervals is this?</summary>

Merging: each letter is an interval from its first to its last place. Overlapping ones have to stay together, and each merged interval is a part.

</details>

<details>
<summary>You cut as soon as the end of the part is reached. Why does that give the most parts?</summary>

No earlier cut is possible, since some letter still comes later. Cutting at the first chance leaves the rest as long as it can be, with every later cut still open.

</details>
