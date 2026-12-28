---
name: production-streaming-process-event-queue
title: The third one before the second (events out of order)
tags: [streaming, reliability]
difficulty: Intermediate
---

## Statement

A program sends messages to another one: open the page, type the name, press the button. They go over the network, and there one can overtake another, one can arrive twice, and one can get lost and be sent again. Whoever handles them as they come presses the button before the name is there.

So each message has a number: 0, 1, 2, … without a gap. The receiver handles them in the order of their numbers. What comes too early waits. What was handled already is thrown away.

Write the class `InOrder`.

- `InOrder(room)`: at most `room` messages can wait.
- `receive(number, message)` returns the list of all messages that can be handled now, in their order.
- `missing()` returns the list of the numbers for which others are waiting: all that have not come and are lower than the largest one that has. The receiver can ask for them once more.

If a message would have to wait and there is no room, it is thrown away, and `receive` returns an empty list. The sender will send it again.

### Example

```python
line = InOrder(room=10)
for number, message in [(0, "open"), (2, "press"), (2, "press"), (4, "close"),
                        (1, "type"), (0, "open"), (3, "wait")]:
    print(number, line.receive(number, message), "missing:", line.missing())
```

```text output
0 ['open'] missing: []
2 [] missing: [1]
2 [] missing: [1]
4 [] missing: [1, 3]
1 ['type', 'press'] missing: [3]
0 [] missing: [3]
3 ['wait', 'close'] missing: []
```

### Rules

- A message with a number that is waiting already is thrown away. The first one stays.
- The message with the number that is needed next never has to wait, so it is handled even if there is no room.
- `room` can be 0. Then only messages in the right order are handled.
- What was thrown away because there was no room does not count as having come, neither in `missing` nor later.

### Hints

<details>
<summary>Hint 1: two things to remember</summary>

The number that is needed next, and those that wait, by their number.

</details>

<details>
<summary>Hint 2: one message can release many</summary>

When the one that was needed has come, look whether the next one is waiting, and then the next, and so on.

</details>

## Theory

### Order out of disorder

This is what TCP does for every connection: each byte has a number, the receiver puts everything in order, and says up to where it has all. So whoever sends over *one* connection needs none of this. It comes back as soon as there are several ways: messages over several connections, a queue with several workers, a phone that was offline and sends what it has kept.

### Handled once

A sender that hears nothing sends again, and so the same message can come twice. The number makes that harmless. "At least once" from the sender and "throw away what I know" at the receiver give together what everybody wants: each message has its effect exactly once.

## Explanation

The room is a limit for the memory. Without it, a single lost message would make the receiver store everything that comes after it, without an end.

What is not in here is a limit for the *time*. If number 7 never comes, everything stands still, forever. A real receiver gives up after some seconds and has to decide: go on without it, or end the whole. For the frames of a video call, it goes on. For the steps of an agent that books a flight, it must not.

Waiting for order also costs time. The words of an answer have to be in order. Independent messages, such as changes to different documents, need order only among those that concern the same one, and then one keeps a number for each document.

## Afterwards

<details>
<summary>What does a receiver do with a message that comes too early, and with one that comes twice?</summary>

The first one waits until all before it are there. The second one is thrown away, because its number was handled or is waiting already.

</details>

<details>
<summary>Why does the place for waiting messages need a limit?</summary>

If one message is lost, all later ones have to wait for it. Without a limit they fill the memory.

</details>
