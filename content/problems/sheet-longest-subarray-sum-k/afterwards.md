<details>
<summary>Why may the left end move on without ever coming back?</summary>

The values are 0 or more, so dropping one from the left never makes the sum larger. Once the sum is too large, no later run can start there.

</details>

<details>
<summary>Which list with a negative value breaks the window, and what do you use then?</summary>

`[2, -1]` with `k = 1`: the whole list fits, but the window drops the 2 at once. With negative values you keep the first position of every prefix sum in a dictionary, and look for `prefix - k`.

</details>
