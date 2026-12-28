<details>
<summary>You want all binary strings without two neighboring ones. What does it save to check while building and not at the end?</summary>

Every path leads to a valid string. For 16 places there are 2584 of them, against 65,536 strings that you would build and test.

</details>

<details>
<summary>Why do the strings come out in dictionary order without a sort?</summary>

At each place the 0 is tried before the 1. A search that tries its choices in order lists its results in order.

</details>

<details>
<summary>You only want to know how many there are. What do you do instead?</summary>

Keep two numbers, the strings that end in 0 and those that end in 1. A 0 may follow both, a 1 only the first. Listing costs as much as the list is long, counting costs one step per place.

</details>
