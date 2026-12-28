<details>
<summary>You have only a lower bound function. How do you count a whole number `target` in a sorted list with it?</summary>

`lower_bound(target + 1) - lower_bound(target)`. Among whole numbers nothing lies between `target` and `target + 1`. For floats this does not hold, and you need the upper bound.

</details>

<details>
<summary>A sorted list has millions of values, but only a few different ones. How do you list them without reading everything?</summary>

Take the first value, find the upper bound of it, and go on there. That makes one search of $\log n$ steps for each different value.

</details>
