---
name: hdl-async-fifo
title: Two clocks that know nothing of each other (asynchronous FIFO)
tags: [hardware, verilog, clocks]
difficulty: Mastery
---

## Statement

A network card gets its words at the pace of the cable, and the chip behind it has a clock of its own. No tick of one has anything to do with a tick of the other. The usual way to bring words across is [a queue of a memory and two pointers](hdl-fifo). The writer writes at its ticks, the reader reads at its own.

But each side has to see the pointer of the other one, and may look while it changes. From 7 to 8, all four bits change, `0111` to `1000`. They do not arrive at quite the same moment, and whoever looks in between can catch any mixture of them. All 16 numbers are possible, and a reader that catches 15 believes that eight more words are there.

The way out is a *Gray code*, in which one step changes one bit only:

$$g = n \oplus \lfloor n/2 \rfloor$$

Whoever looks in between gets the old number or the new one. Both were true a moment ago.

Write the functions `to_gray(n)` and `from_gray(code)`, the way there and back, and a class `AsyncFifo`.

`AsyncFifo(depth, to_reader, to_writer)` is an empty queue. The last two are bundles of wires, objects of the class `Wires` that is given: one side calls `drive(number)`, and the other one `catch()`. The pointers run from 0 to $2 \cdot \text{depth} - 1$ and then begin again. Each side sends its pointer to the other one as a Gray code. What a side catches goes through two registers, and only the second one is looked at, because [the first one may not have settled](hdl-clock-edge).

- `available()` is the number of words that the reader can count on: how far its own pointer is behind the write pointer in its second register.
- `room()` is the number of free places that the writer can count on, by the read pointer in *its* second register.
- `write_tick(word=None)` is one tick of the writer's clock. It returns whether the word was stored, `True` or `False`. The writer
  1. decides whether the word can come in: there is a word, and `room()` is not 0,
  2. moves its first register into the second one, and puts what it catches from `to_writer` into the first,
  3. stores the word and moves its pointer, if step 1 said so,
  4. drives its pointer, as it is now, onto `to_reader`.
- `read_tick(pop=True)` is one tick of the reader's clock, with the same four steps on the other side. A word is taken if `pop` is true and `available()` is not 0. It returns this word, or `None`.

### Example

What can be caught between 7 and 8, with plain numbers and with their codes? Then 1,000 words cross while the two clocks tick in random order.

```python
rng = random.Random(0)
for before, after in ((7, 8), (to_gray(7), to_gray(8))):
    caught = set()
    for _ in range(500):
        wires = Wires(rng)
        wires.drive(before)
        wires.drive(after)
        caught.add(wires.catch())
    print(f"{before:04b} {after:04b}", len(caught))

fifo = AsyncFifo(8, Wires(rng), Wires(rng))
sent, got, writes = 0, [], 0
while len(got) < 1000:
    if rng.random() < 0.5:
        writes += 1
        sent += fifo.write_tick(sent)
    elif (word := fifo.read_tick()) is not None:
        got.append(word)
print(got == list(range(1000)), writes)
```

```text output
0111 1000 16
0100 1100 2
True 1320
```

All words arrive, each once and in order.

### Rules

- `depth` is a power of two, and at least 2. Nothing has to be checked.
- Each tick calls `catch` once and `drive` once, also if no word moves.
- Both sides begin with 0 in all registers.
- `available()` and `room()` lie between 0 and `depth`. They change nothing, and can be asked at any time.
- Words are never `None`. They may be 0.

### Hints

<details>
<summary>Hint 1: the way back from a code</summary>

The highest bit of $n$ and of its code are the same. The next bit of the code is the exclusive or of the two highest bits of $n$. So if you know a bit of $n$, you get the one below it. What do you get if you combine the code with itself moved to the right by 1, by 2, by 3 and so on?

</details>

<details>
<summary>Hint 2: distances on a circle</summary>

Write pointer minus read pointer, modulo $2 \cdot \text{depth}$, is the number of words inside. That holds after the pointers have begun again, too. The free places are the rest.

</details>

<details>
<summary>Hint 3: old and new</summary>

A tick decides with the values from before the tick. Take the decision first, then shift the two registers, then move the pointer.

</details>

## Theory

### Seeing something old does no harm

What a side sees of the other one is always a little out of date. Why does nothing break?

The read pointer only moves forward. An old value says that fewer words have been taken than is true. So `room()` can be too small, and the writer waits a little longer than it must. It never writes over a word that is still needed. In the same way, the reader sees an old write pointer, and `available()` can be too small. It never promises a word that is not there.

Both mistakes are on the safe side. That holds only because each value that is seen was true at some time. A mixture of bits was never true, and it can lie ahead of the truth. In a run of 20,000 ticks with a depth of 8, plain pointers gave an `available()` that was too large 1,293 times. With the Gray code it was never too large.

### What the detour costs

A word is seen two ticks of the reader after it was written, and free room is seen two ticks of the writer after it was made. In the meantime, a small queue is full or empty, and somebody waits. For two clocks that are equally fast on average, as in the example:

| depth | words for each tick of the writer |
| --- | --- |
| 4 | 0.52 |
| 8 | 0.79 |
| 16 | 0.92 |
| 64 | 0.98 |

So a queue between two clocks is made deeper than the bursts alone would ask for.

## Explanation

Suppose the reader wants packets of four words. It waits until `available()` is at least 4 and then takes four words, one at each tick, without looking again. That is what the number is for, and why it must never be too large.

If a side only asks whether the queue is empty or full, it does not need the number. Empty means that the two codes are equal. And if the write pointer is `depth` ahead of the read pointer, the two numbers differ in their highest bit only. In $n \oplus \lfloor n/2 \rfloor$ this bit appears twice, so the codes differ in the two highest bits. That is how one finds it in Verilog:

```verilog
assign full = (gray == {~seen1[K:K-1], seen1[K-2:0]});
always @(posedge write_clk) begin
  seen0 <= read_gray;
  seen1 <= seen0;
  if (push && !full) begin memory[write[K-1:0]] <= word; write <= write + 1; end
end
```

`gray` has to come out of a register of its own. If it came straight from gates, it could flicker while they settle, and more than one bit would change after all.

The words themselves cross without any code. That works because a word is written before the pointer that announces it arrives. By the time the reader learns of it, it has been lying still in the memory for at least a tick.

A simulation that shows only whole numbers on the wires finds none of this. Plain pointers would pass all of its tests. Real projects therefore have a separate check that goes through the whole design and looks for every wire that crosses from one clock to another.

## Afterwards

<details>
<summary>Why are the pointers between two clocks sent as a Gray code?</summary>

Between two neighbors, only one bit changes. Whoever looks during the change gets the old or the new number. With plain binary numbers, several bits change, and one could catch a number that never was.

</details>

<details>
<summary>The writer sees an old value of the read pointer. Why is that harmless?</summary>

It then believes that fewer words were taken than is true. It may wait too long for free room, but it never writes over a word that has not been read.

</details>

<details>
<summary>Through how many registers does a signal from another clock go, and why?</summary>

Two. The first one may hang between 0 and 1 if the signal changes at the moment of the tick. It has a whole tick to settle before the second one takes its value.

</details>
