<details>
<summary>Why is a float a bad key for the slope?</summary>

Two different slopes of large coordinates can be rounded to the same float, and a vertical line has none. The pair `(dx, dy)`, divided by its greatest common divisor and with a fixed sign, is exact.

</details>

<details>
<summary>Each point is compared only with the points behind it in the list. Why is no line missed?</summary>

Every line has a first point in the list, and seen from there all its other points come later. So it is counted in full once.

</details>
