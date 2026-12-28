<details>
<summary>Two search trees should become one balanced tree. Why is it slower to insert one into the other?</summary>

That costs a path for each value, and the result may be a chain. Two sorted lists, one merge and a tree built from the middle take about `m + n` steps.

</details>

<details>
<summary>How do you list the values of both trees in order without making two lists first?</summary>

Let two inorder walks pause at their next value and take the smaller one each time. The memory is then two paths instead of all values.

</details>
