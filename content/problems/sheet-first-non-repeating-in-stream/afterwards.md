<details>
<summary>Letters arrive in a stream, and after each one you name the first that came only once. Why may repeated ones stay inside the queue for a while?</summary>

Only the front one is asked for. You drop repeated letters when they reach the front, which costs less than searching for them in the middle. Heaps are cleaned in the same late way.

</details>

<details>
<summary>A letter was dropped from the queue. Why can it never be an answer again?</summary>

Its count only grows. Ask this about every value that you throw away: may a later input make it important again?

</details>
