<details>
<summary>Every value is at most `k` places away from its sorted place. Among which values must the smallest be, and what follows?</summary>

Among the first `k + 1`. A heap of that size always holds the next one to write, so sorting takes $n \log k$ steps and the memory for `k + 1` values.

</details>

<details>
<summary>The nearly sorted values come as a stream, such as messages with slightly mixed times. When can you pass on the first one?</summary>

As soon as `k` more have arrived. From then on each new message lets one out, in the right order.

</details>

<details>
<summary>For which `k` is insertion sort as good as the heap?</summary>

For a small one: no value has more than `2k` larger ones before it, so it takes at most about `2kn` steps, without a heap. For large `k` the $\log k$ of the heap wins.

</details>
