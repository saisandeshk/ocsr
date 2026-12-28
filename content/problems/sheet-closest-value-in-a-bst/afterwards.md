<details>
<summary>Why must the value closest to a target lie on the path of the search?</summary>

The largest smaller value and the smallest larger one both lie on it, and one of the two is the closest. The sides you leave out are farther away than the node where you left them.

</details>

<details>
<summary>Two values are equally close, and the smaller one should win. How do you write that without a second `if`?</summary>

Compare pairs: `(abs(v - target), v)`. The second part decides only when the first ones are equal.

</details>
