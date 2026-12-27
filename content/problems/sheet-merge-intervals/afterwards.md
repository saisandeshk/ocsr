<details>
<summary>In which order is one pass enough, and why?</summary>

By start. An interval can then only overlap with the last one merged, and once there is a gap, nothing later can close it.

</details>

<details>
<summary>Which input shows that the end has to be `max(last_end, end)`?</summary>

One inside another: `[1, 10]` and `[2, 3]`. Taking the new end would shrink the result to `[1, 3]`.

</details>

<details>
<summary>How does the condition change when intervals that only touch stay separate?</summary>

`start < last_end` instead of `start <= last_end`. Whether touching counts is the first thing to ask about any problem with intervals.

</details>
