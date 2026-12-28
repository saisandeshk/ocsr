<details>
<summary>Two heaps give the median of all numbers so far. What does a window add, and how is it handled?</summary>

Values have to leave, and a heap can remove only its top. Note the value as gone and remove it when it comes to the top. Until then it takes up space but does no harm.

</details>

<details>
<summary>Why does the solution keep the sizes of the two halves in numbers of its own?</summary>

The heaps still contain values that have left the window, so their lengths are too large. The balance has to be right for the values that count.

</details>

<details>
<summary>A sorted list of the window is much simpler. What does it cost?</summary>

Finding the place takes $\log k$, but putting in and taking out move up to `k` entries. For windows of some thousand values that is still quick, because moving a block of memory is.

</details>
