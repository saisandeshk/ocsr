<details>
<summary>Which words of a task say "search among the answers"?</summary>

"The smallest speed (or capacity, or time) that is enough", together with a quick way to check one given speed. If a speed is enough, every larger one is too, so the checks read no, no, yes, yes, yes.

</details>

<details>
<summary>How do you round `p / k` up with whole numbers, and why not with `math.ceil(p / k)`?</summary>

`(p + k - 1) // k`, or `-(-p // k)`. The division `p / k` gives a float, which is not exact for large numbers.

</details>

<details>
<summary>Where do `lo` and `hi` start?</summary>

At 1, the slowest speed there is, and at the largest pile. You eat from one pile per hour, so nothing faster helps.

</details>
