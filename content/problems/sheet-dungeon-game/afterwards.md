<details>
<summary>The knight must never fall below 1. Why do you compute from the end to the start and not the other way?</summary>

From the start two numbers matter, the health now and the lowest so far, and neither way is clearly better. From the end one number is enough: how much you need on entering this cell.

</details>

<details>
<summary>What does `max(1, need - value)` say?</summary>

A cell with a lot of healing would allow a start below 1, but the knight has to be alive when he enters. Health that is found later cannot be used before.

</details>
