<details>
<summary>Cables may be moved to connect all computers. How many moves are needed, and where do the cables come from?</summary>

One less than there are parts. A cable whose ends are connected without it is free, and union-find sees it as an edge that joins nothing.

</details>

<details>
<summary>With `n - 1` cables or more it always works. Why do you not have to count the free ones?</summary>

`c` parts use up `n - c` cables that join something. All others are free, and these are at least `(n - 1) - (n - c) = c - 1`, as many as are needed.

</details>
