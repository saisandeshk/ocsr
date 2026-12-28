<details>
<summary>Two pointers skip signs that do not count. Why is one step per round safer than an inner loop that skips them all?</summary>

With one step the test `i < j` is asked before each read. An inner `while` has to repeat that test, or it runs out of the string: `"!!"` is the input that shows it.

</details>

<details>
<summary>You could clean the string first and compare it with its reverse. What do the two pointers gain?</summary>

No second copy, and they stop at the first difference. For short strings the version with the copy is as good and quicker to read.

</details>
