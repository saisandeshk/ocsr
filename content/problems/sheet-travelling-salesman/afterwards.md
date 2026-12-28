<details>
<summary>On a round trip through all cities, what must you know about the way so far, and what may you forget?</summary>

Which cities have been visited and in which one you are now. The order in between does not matter for the rest. That turns `n!` orders into $n \cdot 2^n$ situations.

</details>

<details>
<summary>Why is the city you are in now a part of the state?</summary>

The next step costs `dist[last][nxt]`. The set of visited cities alone does not say from where you go on.

</details>

<details>
<summary>In which order do you go through the sets?</summary>

In rising order as numbers. Adding a city sets one more bit and makes the number larger, so each set is finished before it is extended.

</details>
