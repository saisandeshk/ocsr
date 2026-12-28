<details>
<summary>"You may flip at most `k` zeros." How do you say the same without changing anything?</summary>

Find the longest window with at most `k` zeros. Many tasks that let you change something become a question about what a window may contain.

</details>

<details>
<summary>The bits come as a stream, and you cannot look back at old ones. What do you keep instead of the window?</summary>

The positions of the last `k + 1` zeros. The longest good run that ends now begins right behind the oldest of them, or at the very front while there are fewer.

</details>
