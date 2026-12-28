<details>
<summary>All pieces of length 10 go into a set. Why is that fine here, and when would it not be?</summary>

Cutting out and hashing a piece reads all its letters, which are only 10. For pieces of length 10,000 it would be $n$ times 10,000 steps. Then a rolling hash makes the next piece from the last one in constant time.

</details>

<details>
<summary>There are only four letters. How do you store a piece of ten in one number without any collision?</summary>

Two bits for each letter make 20 bits. The next piece is `((code << 2) | letter) & mask`: the new letter comes in, and the mask cuts off the oldest.

</details>
