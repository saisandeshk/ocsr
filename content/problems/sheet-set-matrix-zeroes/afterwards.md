<details>
<summary>What goes wrong when you clear rows and columns as soon as you meet a 0?</summary>

The zeros that you write are taken for zeros of the input, and they spread. Decide first, change afterwards. The same trap waits wherever a grid is changed while it is being read.

</details>

<details>
<summary>How do you remember the rows and columns without memory that grows with the matrix?</summary>

In the first row and the first column: a 0 there marks its column or its row. Whether these two have to be cleared themselves goes into two flags, and they are cleared last.

</details>
