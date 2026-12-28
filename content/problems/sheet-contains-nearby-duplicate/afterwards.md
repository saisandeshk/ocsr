<details>
<summary>"Two equal values at most `k` places apart." Which two things can you keep while you walk?</summary>

The set of the last `k` values, from which the oldest leaves, or a dictionary with the last position of each value. The first needs memory for `k` values, the second for all different ones.

</details>

<details>
<summary>Why is the lookup done before the value is stored?</summary>

Otherwise it finds itself. The same trap waits in every search for a partner: with `k = 0` nothing may be found.

</details>

<details>
<summary>Now the two values may differ by up to `t` as well. What do you keep instead of a set of values?</summary>

Buckets that are `t + 1` wide: `x // (t + 1)`. A partner is in the same bucket or in one of the two beside it, and there you compare exactly.

</details>
