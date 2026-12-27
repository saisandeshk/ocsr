<details>
<summary>"Find two that add up to ..." in a list that is not sorted: what do you keep while you walk, and what do you ask it?</summary>

A dictionary from value to position. For each `x` you ask for `target - x`, the only partner that fits. That turns the inner loop into one lookup.

</details>

<details>
<summary>The list is sorted. What gets better?</summary>

Two ends that move towards each other do it without a dictionary: a sum that is too small moves the left one, a sum that is too large moves the right one.

</details>

<details>
<summary>Why does the dictionary keep the first position of a value and not the last one?</summary>

The rule asks for the smallest `i`. With `[3, 3, 1]` and target 4 the answer is `[0, 2]`, and a dictionary that overwrites gives `[1, 2]`.

</details>
