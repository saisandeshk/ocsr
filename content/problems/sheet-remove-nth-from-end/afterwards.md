<details>
<summary>How do you find the `n`-th node from the end without knowing the length?</summary>

With two pointers that keep a distance of `n`. When the first is at the last node, the second is right before the one to remove.

</details>

<details>
<summary>Which input shows that you need an extra node in front of the head?</summary>

`[1]` with `n = 1`, and every case in which the head goes: otherwise there is no node whose `next` you could change.

</details>
