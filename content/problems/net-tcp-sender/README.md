---
name: net-tcp-sender
title: One packet in a hundred is lost, and nobody says which (TCP, the sender)
tags: [networking, simulation, estimation]
difficulty: Mastery
---

## Statement

A file goes over a line that loses some packets, delays others, and says nothing about it. The receiver [puts the pieces in order](net-tcp-receiver) and answers each one with the number of the next byte that it is waiting for. Everything else is up to the sender. It has to notice what is missing, send it again, and find out how much the line can take. At the end you see why a very fast line becomes slow when it loses one packet in a hundred.

Write two classes. Times are in seconds, and the bytes of the file are numbered from 0.

`Timer` knows how long to wait for an answer. This is its attribute `wait`, which is 1.0 at the beginning.

- `measure(trip)` takes the time $t$ of a round trip. The first one sets the mean $m = t$ and the spread $s = t / 2$. Each later one sets first $s \leftarrow \frac34 s + \frac14 |t - m|$ and then $m \leftarrow \frac78 m + \frac18 t$. Afterwards, `wait` is $m + 4s$, but at least 0.2.
- `double()` makes `wait` twice as long, but at most 60.

`Sender(data, size, room)` sends `data` in segments of `size` bytes. Only the last one may be shorter. `room` is the number of bytes for which the receiver has room.

- `send(now)` returns the list of the segments that go on the line now, each as `(number of its first byte, bytes)`.
- `hear(now, ack, room)` takes an answer. All bytes before `ack` have arrived, and from there on there is room for `room` bytes.
- `ring(now)` is called when the time `alarm` has come.

Its attributes are `timer`, `room` from the last answer, `alarm` (`inf` if there is nothing to wait for) and `window`, the number of segments that it dares to have on the line. `window` starts at 10.0.

### Example

The function `transfer` at the end of the starter plays the line and the receiver. A round trip takes a tenth of a second. The last two columns are the segments per round trip, and what the formula $\sqrt{3 / (2p)}$ says for the loss $p$.

```python
text = b"It arrives whole, in order, and only once. " * 3500
for loss in (0, 0.001, 0.01, 0.1):
    got, seconds, sent = transfer(Sender(text, size=10, room=2**20), loss)
    print(loss, got == text, sent, "segments", round(seconds, 1), "s", end=" ")
    speed = len(text) / 10 / (seconds / 0.1)
    print(round(speed, 1), round((1.5 / loss) ** 0.5, 1) if loss else "-")
```

```text output
0 True 15050 segments 1.1 s 1368.2 -
0.001 True 15095 segments 31.9 s 47.2 38.7
0.01 True 15265 segments 133.9 s 11.2 12.2
0.1 True 17454 segments 805.1 s 1.9 3.9
```

A loss of one percent makes 134 seconds out of one, on a line that could carry any amount.

### Rules

- **What may go.** A new segment goes if, together with it, at most `int(window) * size` bytes are on the line, and if it does not reach beyond `ack + room` of the last answer (at the beginning `room`). On the line are all bytes that have been sent and not confirmed, less `size` for each repeated answer that has been counted, since each of them says that something has arrived. A shorter last segment counts like a full one.
- **An answer confirms something new.** The count of repeated answers goes back to 0. `window` grows by 1 if it is below the *limit*, else by `1 / window`. The limit is infinite at the beginning. The alarm is set to `now + timer.wait`, or to `inf` if everything that was sent is confirmed.
- **The same answer once more** while something is unconfirmed is counted. With the third one, the first unconfirmed segment is taken for lost. The limit becomes `max(window / 2, 2)`, `window` becomes the limit, and the next `send` returns this segment before all others, whatever the window says.
- **The repair** lasts until everything is confirmed that had been sent when the loss was noticed. As long as it lasts, an answer that confirms something new shows the next gap: the segment there goes first in the next `send`, and `window` stays as it is. Repeated answers are counted, but the third one starts nothing new. The answer that ends the repair lets `window` grow again, like any other that confirms something new.
- **The alarm rings.** The limit is computed as above, `window` becomes 1.0, the timer doubles, the count of repeated answers goes back to 0, and a repair ends. The sender starts again behind the last confirmed byte, as if nothing beyond it had been sent.
- After an alarm or a repair, repeated answers count again only when more is confirmed than had been sent when the loss was noticed. Until then they may belong to old segments.
- `send` sets the alarm to `now + timer.wait` if it returns something and no alarm is set. `ring` leaves no alarm set.
- **Measuring.** The sender notes when each segment is sent for the first time. If an answer confirms up to the end of such a segment, the time since then is measured, before the alarm is set. When any segment is sent once more, all times noted until then are forgotten.
- An answer with a smaller `ack` than an earlier one changes nothing. The receiver always has room for at least one segment.

### Hints

<details>
<summary>Hint 1: three numbers for the stream</summary>

You need the first unconfirmed byte, the next byte to send, and the highest byte that has ever been sent. After the alarm, the second goes back to the first, and the third stays. What does it say about a segment if it begins before the third?

</details>

<details>
<summary>Hint 2: let only send talk</summary>

`hear` and `ring` do not send anything. They change the numbers, and note at most that the first unconfirmed segment has to go again. `send` then has two parts: this one segment, and a loop over new ones.

</details>

<details>
<summary>Hint 3: when is a loss a new loss?</summary>

If five segments of one window are lost, `window` should be halved once. Note how far you had sent when the first loss was noticed. As long as not all of that is confirmed, every gap belongs to the same loss.

</details>

## Theory

### Why the speed depends on the loss

After the beginning, the window moves like a saw. It grows by one segment per round trip up to some $W$, a segment is lost, and it starts again at $W / 2$. So from one loss to the next there are $W / 2$ round trips, with $\frac34 W$ segments in each on average. Together this makes

$$
\frac W2 \cdot \frac{3W}4 = \frac38 W^2
$$

segments. If one of $1/p$ segments is lost, this has to be equal to $1/p$. So $W = \sqrt{8 / (3p)}$, and the average is

$$
\frac34 W = \sqrt{\frac{3}{2p}} \approx \frac{1.22}{\sqrt p}
$$

segments per round trip. The speed of the line does not appear. With $p = 1\%$, segments of 1,460 bytes and a round trip of 100 milliseconds, this is 1.4 megabits per second, also over a cable for ten gigabits. A loss that is four times as frequent halves the speed, and so does a round trip that is twice as long.

If much is lost, there are often fewer than three answers to repeat. Then only the alarm helps, and the sender is slower than the formula says.

## Explanation

The sender knows nothing for certain. A missing answer can mean that the segment was lost, or the answer, or that both are on their way. All its rules are guesses with a price. Three repetitions and not one, because segments that overtake each other also make one or two. Four times the spread, because an alarm that rings too early sends again what was only slow.

*Measuring* hides the worst trap. If a segment was sent twice, nobody knows which of the two an answer belongs to. So its time must not be measured, which is known as Karn's rule. But the segments behind it have to be forgotten too. They were sent once, and they were waiting at the receiver until the gap was closed, so the measured time includes the whole wait. If they stay noted, each long wait makes the next one longer. On a line that loses every fifth packet, a sender with this mistake needed more than 700 years of simulated time for the file from the example. The one on this page needs about two hours.

A loss is taken as a sign that the line is full, because in a cable that is what loss usually means: a queue somewhere has overflowed. All senders that share the line then slow down together. On a radio link packets get lost for other reasons, and slowing down does not help. That is why networks such as Wi-Fi send lost frames again themselves, and TCP hardly notices.

Today's systems go further. The receiver also lists the pieces that came early (SACK), so that several gaps are repaired in one round trip. CUBIC, the default in Linux, lets the window grow with the time since the last loss, and BBR measures the speed of the line instead of waiting for a loss. The real sender has one more alarm: if the receiver has no room at all, it asks now and then, since the answer that announces new room may be lost as well.

## Afterwards

<details>
<summary>How does a TCP sender notice that a segment is lost?</summary>

Either the same answer comes three more times, since later segments arrived and the gap stayed. Or no answer comes until the alarm. The first way takes about one round trip, and the second one is the last resort.

</details>

<details>
<summary>How does the speed of a classic TCP connection depend on the loss and on the round trip?</summary>

It is about 1.22 segments divided by the round trip and by the square root of the loss. Four times the loss halves the speed, and so does twice the round trip.

</details>

<details>
<summary>Why must the time of a segment that was sent twice not be measured?</summary>

The answer may belong to the first one or to the second one. The measured time could be far too long or far too short, and the timer would follow it.

</details>
