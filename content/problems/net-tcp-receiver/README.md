---
name: net-tcp-receiver
title: The pieces arrive in any order, and come out in the right one (TCP, the receiver)
tags: [networking, buffers]
difficulty: Advanced
---

## Statement

The Internet carries packets, and promises nothing. They may get lost, overtake each other, or arrive twice. A program that reads from a connection sees none of this. It gets every byte once and in order. This is the work of TCP, and its more interesting half is done by the receiver, with a buffer and two numbers that it sends back.

Every byte of the stream has a number, the *sequence number*. A segment is a piece of the stream together with the number of its first byte. The receiver answers each segment with

- the *acknowledgment*, the number of the next byte that it is waiting for. All bytes before it have arrived without a gap;
- the *window*, how many bytes from there on it is willing to take.

Write a class `Receiver(first, room)`. `first` is the number of the first byte of the stream, and `room` the size of the buffer.

- `receive(seq, data)` takes a segment and returns the pair `(acknowledgment, window)`.
- `read(n)` gives the program the next bytes of the stream, at most `n`, and only those before the first gap. They leave the buffer.

The buffer holds the bytes that wait to be read, and those that came early. So the window is `room` minus the number of the bytes that are in order and have not been read. Bytes behind the window are thrown away.

### Example

The segment with "world" overtakes the one before it, and that one arrives twice.

```python
r = Receiver(first=1000, room=20)
print(r.receive(1000, b"hello "))
print(r.receive(1012, b"world"))
print(r.receive(1006, b"brave "), r.receive(1006, b"brave "))
print(r.read(8), r.read(100))
print(r.receive(1017, b"!"))
```

```text output
(1006, 14)
(1006, 14)
(1017, 3) (1017, 3)
b'hello br' b'ave world'
(1018, 19)
```

After "world", the answer is the same as before, because "brave " is still missing. When it comes, the number jumps over both.

### Rules

- Sequence numbers have 32 bits. After $2^{32} - 1$ comes 0. So numbers, also the acknowledgment, are always taken modulo $2^{32}$.
- A segment may begin before the byte that is waited for, or end behind the window, or both. The bytes within the window count.
- A segment belongs to the past if its beginning is at most $2^{31}$ numbers before the byte that is waited for.
- If a byte arrives twice, it has the same value both times.
- Bytes that came early do not make the window smaller.
- `room` is at most $2^{20}$. An empty segment is allowed, and is answered like any other.

### Hints

<details>
<summary>Hint 1: count from what you are waiting for</summary>

Turn `seq` into a distance from the next expected byte: negative for the past, positive for the future. All other questions are then about small ordinary numbers, and the circle does not appear any more.

</details>

<details>
<summary>Hint 2: where to put early bytes</summary>

Two containers are enough: one for the bytes in order, and one for those that came early, with their distance or their full position as a key. After each segment, move over what now fits.

</details>

## Theory

### Which of two numbers is the later one?

On a circle of $2^{32}$ numbers, "larger" has no meaning. But the sender is never far ahead of the receiver. So for two numbers one takes the shorter way around: the distance from $a$ to $b$ is

$$
\left( b - a + 2^{31} \right) \bmod 2^{32} - 2^{31}
$$

It lies between $-2^{31}$ and $2^{31} - 1$. If it is negative, $b$ belongs to the past. This works as long as no two numbers that are still in use are more than half a circle apart.

### What the window does to the speed

The sender must not have more bytes on the way than the window says. After a full window, it has to wait for an answer, and this takes one round trip $R$. So with a window of $W$ bytes the speed is at most

$$
\frac{W}{R}
$$

With 65,535 bytes, the largest number that fits in the original field, and 100 milliseconds, this is 5 megabits per second, however good the line is. That is why both sides agree on a factor for the window at the beginning.

## Explanation

The answer names only the next missing byte. This has a nice property: no single answer is important. If one is lost, the next one contains everything that it has said. If "world" arrives and nothing before it, the answer is repeated, and three repetitions tell the sender that a piece is missing and more recent ones have arrived. It sends that piece again without waiting for a timer. Modern receivers add a list of the pieces that came early (SACK).

The window protects the *program* that reads. If it is slow, the buffer fills up, the window goes to 0, and the sender stops. How much the *network* can take is another question, and [the sender has to find out](net-slow-start) for itself.

The frequent mistakes are at the edges. A segment that is sent again may be cut in another way than before, so that it begins in the past and ends in the future. Whoever drops it because of its beginning loses the new bytes, waits forever, and the connection hangs. And a comparison such as `seq < expected` works for months and fails when the numbers pass 4,294,967,295, at an amount of data that no test ever sends. Therefore the first number is chosen at random, for this reason and for safety, and the case comes up early.

PostgreSQL compares the numbers of its transactions in the same way on a circle of the same size, and there the half that must not be exceeded is a serious matter.

## Afterwards

<details>
<summary>What does the acknowledgment number in TCP say?</summary>

The number of the next byte that the receiver is waiting for. Everything before it has arrived without a gap. Pieces that came early are not mentioned.

</details>

<details>
<summary>What is the receive window for?</summary>

It says how many more bytes the receiver has room for. If the program reads slowly, the window becomes smaller and the sender waits.

</details>

<details>
<summary>How fast can a connection be with a window of 64 KB and a round trip of 100 ms?</summary>

At most one window per round trip, about 650 KB per second. For more, the window must be larger or the way shorter.

</details>
