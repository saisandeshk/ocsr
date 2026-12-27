<details>
<summary>Why does the search start at `max(weights)` and not at 1?</summary>

A smaller ship cannot carry the heaviest package at all. The check would give that package a day of its own and count it as shipped.

</details>

<details>
<summary>Loading each day as full as possible is a greedy check. Why does it find the fewest days?</summary>

A package that still fits today can only make tomorrow lighter. So no other plan is ahead of this one after any day.

</details>
