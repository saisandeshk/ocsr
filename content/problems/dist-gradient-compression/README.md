---
name: dist-gradient-compression
title: Send the largest few, and forget none of the others (error feedback)
tags: [distributed, compression]
difficulty: Advanced
---

## Statement

Cards that train together send each other their gradients after every step. If the network between them is slow, they spend more time on that than on learning. Most entries of a gradient are small, so it is tempting to send only the largest hundredth. That saves nearly all of the traffic. It can also stop the training completely, and one addition prevents this.

The danger: if a card always has the same few large entries, the others are never sent. The remedy is a memory. What a card did not send, it keeps, and adds it to its next gradient. So a small entry that always points in the same direction grows in the memory until it is among the largest, and then it is sent, with all that has come together.

Write

- the class `Sender(size, k)` for one card. `send(gradient)` adds what is left from earlier calls to the gradient, $(\text{size},)$, and returns the pair `(places, values)` of the `k` entries with the largest absolute values. What it does not send stays in the attribute `rest`, an array of the shape $(\text{size},)$, which is all 0 at the start.
- `mean_of(messages, size)`: takes one such pair from each card and returns the mean of their gradients as a full array. An entry that a card did not send counts as 0.

### Example

Two cards look for the point (1, 2, 0), and each may send one entry of three. The data of each card also pull hard at the third entry, in opposite directions. Without a memory, both cards always send only this one, and in the mean it cancels.

```python
pull = np.array([0.0, 0.0, 5.0])
for remember in (False, True):
    w = np.zeros(3)
    cards = Sender(3, k=1), Sender(3, k=1)
    for _ in range(400):
        slope = w - np.array([1.0, 2.0, 0.0])
        sent = [cards[0].send(slope + pull), cards[1].send(slope - pull)]
        w = w - 0.02 * mean_of(sent, 3)
        if not remember:
            for card in cards:
                card.rest[:] = 0
    print(remember, w.round(1))
```

```text output
False [0. 0. 0.]
True [1.  1.9 0. ]
```

### Rules

- `places` is in increasing order, and `values` in the same one.
- Of equal absolute values, the ones that stand first are sent.
- `k` lies between 1 and `size`. The gradient that is passed in is not changed.
- Two cards may send the same place.

### Hints

<details>
<summary>Hint 1: nothing gets lost</summary>

After each call, what was sent and what is in `rest` add up to the gradient and the old `rest`. Which entries of the sum have to be set to 0?

</details>

<details>
<summary>Hint 2: put values into a full array</summary>

`total[places] += values` adds each value at its place. Within one message all places are different, so nothing is overwritten.

</details>

## Theory

### Why nothing is lost

Let $g_t$ be the gradients of a card and $r_t$ its memory after step $t$. What it has sent up to then is

$$\sum_{i=1}^{t} g_i - r_t$$

All gradients so far, except for what is in the memory at this moment. Without the memory, every part that was not sent would be missing from this sum forever. With it, everything arrives, only later. The error does not grow with the number of steps.

### What it costs

An entry that waits for 100 steps arrives as one large step, and it was computed at weights that are out of date. So the learning rate has to be smaller than without compression, or the late steps go too far. And the traffic is not quite $k / \text{size}$, because the places have to be sent too: a value of 4 bytes needs an index of 4 more.

## Explanation

The method is called *error feedback*. The same trick helps with every way to make a message smaller: whoever rounds gradients to 8 bits, or to their sign alone, should keep the rounding error and add it to the next one. In sound and pictures it has been known for a long time. There it is called *dithering* or *noise shaping*, and the error of one point is passed on to its neighbor.

Between cards in the same machine, the wires are so fast that all this is not worth the effort. It pays where the network is slow: between data centers, or when many people train together from home.

With `argpartition` instead of a full sort, picking the largest entries takes time in proportion to `size`. For millions of entries that matters, since the time for choosing must not eat up what the shorter message saves.

## Afterwards

<details>
<summary>Why can a training stand still if each card sends only its largest gradients?</summary>

Entries that are never among the largest are never sent, even if all cards agree on them. What is sent may cancel between the cards.

</details>

<details>
<summary>What is error feedback?</summary>

A card keeps what it did not send, and adds it to its next gradient. Everything arrives, only later.

</details>
