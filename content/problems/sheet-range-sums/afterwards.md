<details>
<summary>`prefix[i]` is the sum of the first `i` values. Write the sum of `nums[l..r]`, both ends included. Why does `prefix` start with a 0?</summary>

`prefix[r + 1] - prefix[l]`. With the 0 in front, a range that starts at index 0 needs no case of its own: it takes away the sum of nothing.

</details>

<details>
<summary>Which words of a task point to prefix sums?</summary>

Many questions about sums of stretches in a list that does not change, or a search for a stretch with a given sum. One pass prepares, and then each answer is one subtraction. When values change between the questions, a Fenwick tree takes their place.

</details>

<details>
<summary>The trick works because one sum can be taken away from another. Does it work for XOR, for products, for the maximum?</summary>

For XOR, which undoes itself. For products as long as no value is 0. Not for the maximum: the largest of the first `r + 1` values does not tell you the largest from `l` on.

</details>
