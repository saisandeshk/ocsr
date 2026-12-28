<details>
<summary>The depth decides which brackets are the outer ones. Why is it tested before the change for `(` and after it for `)`?</summary>

Both brackets of a pair have to be judged at the same depth, the one outside of the pair. For the opening one that is the depth before it, for the closing one the depth behind it.

</details>

<details>
<summary>You want to split `f(a, g(b, c)), h(d)` at the outer comma only. How?</summary>

With the same counter: split at a comma where the depth is 0. A plain `split(",")` cuts inside the brackets too.

</details>
