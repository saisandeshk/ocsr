---
name: hdl-fifo
title: A queue made of a memory and two pointers (FIFO)
tags: [hardware, verilog, queues]
difficulty: Intermediate
---

## Statement

A camera sends its pixels in bursts, and the part of the chip behind it works at an even pace. Between them stands a queue. There is one in nearly every place of a chip where two parts work at different speeds.

In hardware, nothing can be moved up when the first one leaves. The words stay where they are, and two *pointers* move: `write` is the place for the next word that comes, `read` is the place of the next one that goes. Both start again at 0 after the last place.

If both point to the same place, the queue is either empty or full. To tell which, each pointer gets one bit more than the memory needs. For a memory of $n$ words, the pointers run from 0 to $2n - 1$, and the place in the memory is the pointer modulo $n$. The two are equal if the queue is empty. They differ by exactly $n$ if it is full.

Write a class `Fifo` and a function that uses it.

- `Fifo(depth)` is an empty queue for `depth` words. Its attributes are `memory`, a list of `depth` places, and the numbers `write` and `read`. It has no others.
- `empty()` and `full()` say whether nothing is there, and whether there is no more room.
- `tick(push=None, pop=False)` is one [tick of the clock](hdl-clock-edge). `push` is a word that wants to come in, or `None`. `pop` says whether somebody wants to take one. It returns a pair: whether the word was stored, and the word that was taken, or `None`.
- `smallest_depth(pushes, pops)`: two lists of the same length say for each tick whether a word comes and whether one is asked for. Return the smallest power of two that is enough as a depth, so that no word is refused.

### Example

A memory of 4 words, and then a camera that sends 64 words in a row and rests for 64 ticks. The reader is ready at every second tick, which is as fast on average.

```python
fifo = Fifo(4)
print([fifo.tick(word)[0] for word in "abcde"], fifo.write, fifo.read, fifo.full())
print([fifo.tick(pop=True)[1] for _ in range(3)], fifo.write, fifo.read)
print(fifo.tick("f"), fifo.memory, fifo.write)

bursts = ([True] * 64 + [False] * 64) * 3
even = [t % 2 == 0 for t in range(384)]
pops = [t % 2 == 1 for t in range(384)]
print(smallest_depth(bursts, pops), smallest_depth(even, pops))
```

```text output
[True, True, True, True, False] 4 0 True
['a', 'b', 'c'] 4 3
(True, None) ['f', 'b', 'c', 'd'] 5
64 1
```

The word `f` takes the place of `a`. Both patterns at the end bring 192 words in 384 ticks. The even one needs room for one word. In the bursts, 32 words are waiting when the last one comes. A depth of 32 is not enough: the queue is full at this tick, and a full queue refuses a word even while another one leaves.

### Rules

- Whether a word can come or go is decided by what was there *before* the tick. So a full queue refuses a word even if another one leaves at the same tick, and a word that comes into an empty queue cannot be taken at the same tick.
- A word that is refused changes nothing. Taking from an empty queue changes nothing and gives `None`.
- What was taken may stay in the memory until it is written over.
- `depth` is a power of two, and 1 is one of them. Everything else raises a `ValueError`.
- Words are never `None`. They may be 0 or an empty text.

### Hints

<details>
<summary>Hint 1: decide first, change then</summary>

Compute two truth values before anything changes: will the word be stored, and will one be taken? After that, the order of the changes does not matter much. For which case does it still matter whether you read the memory before you write into it?

</details>

<details>
<summary>Hint 2: full, in one comparison</summary>

"They differ by $n$" on a circle of $2n$ places: the lower bits are the same, and the highest one is different. Which operation turns over a single bit?

</details>

<details>
<summary>Hint 3: the smallest depth</summary>

Try 1, 2, 4 and so on, and let the pattern run through each. Why does this always come to an end?

</details>

## Theory

### How deep must it be?

During a burst of $b$ words, one at each tick, the reader takes the part $r$ of the ticks. When the burst ends, $b(1 - r)$ words are waiting. For 64 words and $r = 1/2$ that is 32. Add one place, for the word that comes while another one is about to leave.

After the burst, the reader needs $b(1-r)/r$ more ticks to clear the queue. If the next burst comes earlier, some words are still there, and with each burst it gets worse. Then no depth is enough for ever. So the queue helps with bursts. It does not help against a reader that is too slow on average.

### Why a power of two

A pointer of $k$ bits goes back to 0 by itself after $2^k - 1$. With $2^k = 2n$, the wires need no comparison and no division: the lower bits are the address, and the highest one says how often the pointer has gone around, modulo 2.

## Explanation

In Verilog, the whole control is this:

```verilog
assign empty = (write == read);
assign full  = (write == {~read[K], read[K-1:0]});
always @(posedge clk) begin
  if (push && !full)  begin memory[write[K-1:0]] <= word; write <= write + 1; end
  if (pop  && !empty) read <= read + 1;
end
```

`full` compares with the read pointer, whose highest bit is turned over. In Python, `read ^ depth` does the same.

There are two other ways. One can keep a counter of the words. But then both sides change the same register at the same tick, and that becomes impossible when [each side has a clock of its own](hdl-async-fifo). Or one gives up one place of the memory and calls the queue full when a single place is left. The extra bit costs one register for each pointer and wastes nothing.

Why does a full queue refuse a word while another one is leaving? It could accept it. But then `full` would depend on whether the reader takes something at this very tick, and the reader's answer may depend on yet another queue behind it. In a row of queues, the [critical path](hdl-critical-path) would go through all of them. Deciding by the registers alone cuts it off.

Chips usually call the two questions *valid* and *ready*: the sender says "here is a word", the receiver says "there is room", and the word moves at the tick at which both are true.

## Afterwards

<details>
<summary>Both pointers of a queue point to the same place of the memory. Is it empty or full?</summary>

One cannot tell from the place. So each pointer has one more bit, which says whether it has gone around once more. If all bits are equal, the queue is empty. If only the highest one differs, it is full.

</details>

<details>
<summary>When does a deeper queue not help?</summary>

If the reader is slower than the writer on average. Then every queue is full at some time. A queue evens out bursts, and nothing else.

</details>

<details>
<summary>How deep must a queue be for a burst of b words, if the reader takes one at a part r of the ticks?</summary>

About $b(1 - r) + 1$ words: what has come minus what has gone by the end of the burst, and one place for a word that comes while another one leaves.

</details>
