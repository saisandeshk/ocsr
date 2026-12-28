<details>
<summary>A power of four has one 1 in binary. What else has to be true, and how do you test it?</summary>

The 1 stands at an even place, counted from 0. The number `0x5555...` has ones exactly there, so AND with it must not be 0.

</details>

<details>
<summary>Why is the test with this mask alone not enough?</summary>

It says only that some 1 is at an even place. 5 is `101` and passes. The test for a single 1 has to come with it.

</details>

<details>
<summary>How can `bit_length` replace the mask?</summary>

For a single 1 at place `p` it gives `p + 1`. So a power of two is a power of four when its `bit_length` is odd.

</details>
