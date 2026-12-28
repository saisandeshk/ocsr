<details>
<summary>Two sorted lists are walked together, and the two values in front differ. Why may you throw away the smaller one?</summary>

The other list is already past it: everything still to come there is at least as large as its front value, which is larger. So the smaller one can have no partner any more.

</details>

<details>
<summary>After a match both pointers move on. What would the result be if you counted each shared value only once?</summary>

Then you compare with the last value written before you append, as in a union without repeats. As it stands, a value that appears `x` and `y` times is matched `min(x, y)` times.

</details>

<details>
<summary>One list is short, and the other has millions of values. What is better than walking through both?</summary>

Search each value of the short list in the long one by halving, and begin where the last search ended. The cost is then $m \log n$ instead of $m + n$.

</details>
