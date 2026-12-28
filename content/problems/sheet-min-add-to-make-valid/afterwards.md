<details>
<summary>Why does the difference between the numbers of `(` and `)` not tell how many brackets are missing? Give a string.</summary>

For `")("` it is 0, and two are missing. Order matters: a `)` with nothing open before it can never be matched by a later `(`.

</details>

<details>
<summary>A walk leaves `a` closing brackets without a partner, and then `b` opening ones. How many have to be turned around, if you may not insert any?</summary>

Half of each, rounded up. The leftovers read `)))...(((`, and turning one of two equal neighbors makes a pair. One left over on each side needs two turns.

</details>
