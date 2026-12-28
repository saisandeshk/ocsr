<details>
<summary>What goes wrong with `int(n ** (1 / m))` as the `m`-th root, and how do you repair it?</summary>

`64 ** (1 / 3)` gives 3.9999999999999996, and `int` makes it 3. Round to the nearest whole number instead, and check it with whole numbers: `x ** m == n`.

</details>

<details>
<summary>The search for an exact root has three branches, while the search for a border has two. When do you need the third?</summary>

When only an exact hit counts: then you can return at once, and an empty range means that there is none. For "the first that is enough" a hit is not special, so two branches do.

</details>

<details>
<summary>Why is it worth looking for a small upper end before you search for the `m`-th root?</summary>

The test raises the middle to the power `m`, and a middle near `n` gives a gigantic number. With `b` bits in `n`, the root has at most about `b / m` bits.

</details>
