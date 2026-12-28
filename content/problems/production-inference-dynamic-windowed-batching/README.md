---
name: production-inference-dynamic-windowed-batching
title: How long to wait for company
tags: [inference, serving, simulation]
difficulty: Intermediate
---

## Statement

A GPU classifies 32 pictures in hardly more time than one. But requests do not arrive in groups of 32. A server can run each request at once and waste most of the GPU, or let the first one wait a little, in the hope that others come. *Dynamic batching* has two limits for this: a batch starts when it is full, or when its first request has waited long enough.

Follow such a server with one GPU. `arrivals` lists when the requests come, in seconds and in order.

- The next batch is for the request that has waited the longest. It starts as soon as `max_batch` requests are there or this first one has waited for `max_wait` seconds, whichever comes first. If the GPU is still busy then, it starts when the GPU is free.
- It takes all requests that are there at its start, the oldest first, but not more than `max_batch`.
- A batch with $n$ requests takes `seconds(n)` seconds, and all its requests are answered at its end. `seconds` is a function that is passed in.

Write `serve(arrivals, max_batch, max_wait, seconds)`. It returns a list with a tuple `(start, end, size)` for every batch, in order.

### Example

Eight requests, one every 0.1 seconds. A batch takes 0.5 seconds and 0.01 more for each request. Without waiting, the first one gets the GPU for itself, and the last one is done later.

```python
arrivals = [i / 10 for i in range(8)]

def seconds(n):
    return 0.5 + 0.01 * n

for max_wait in (0.0, 0.3):
    batches = serve(arrivals, 4, max_wait, seconds)
    print([tuple(round(x, 2) for x in batch) for batch in batches])
```

```text output
[(0.0, 0.51, 1), (0.51, 1.05, 4), (1.05, 1.58, 3)]
[(0.3, 0.84, 4), (0.84, 1.38, 4)]
```

### Rules

- A request that comes exactly at the start of a batch still belongs to it, if there is room.
- `max_batch` is at least 1, and `max_wait` at least 0. Without requests, the list is empty.
- `arrivals` is not changed.

### Hints

<details>
<summary>Hint 1: when does the next batch start?</summary>

There are three moments: when the batch would be full, when the first request loses its patience, and when the GPU is free. How do a minimum and a maximum make one moment out of them?

</details>

<details>
<summary>Hint 2: and if it never gets full?</summary>

If fewer requests are left than fit into a batch, it will not be full at any time. Which number stands for "never"?

</details>

<details>
<summary>Hint 3: who comes along?</summary>

Once the start is known, walk on from the first request, as long as the next one has arrived and there is room.

</details>

## Theory

### Little load, much load

If requests come rarely, waiting is a loss. Nobody else comes, and the request is answered `max_wait` later than it could be.

If they come faster than the GPU can answer them one by one, the queue fills while the GPU works, and the next batch is large without any waiting. In the first line of the example, only the first batch is small. After that, the limit on waiting does not matter any more.

Between the two, a short wait pays off. A usual choice is a small part of the time that a batch takes, since a request that comes a moment too late has to wait for the whole next batch.

## Explanation

The start is `max(free, min(full, first + max_wait))`. The order of the two is the whole idea: the limits of the batch say when it *may* start, and the GPU says when it *can*.

A common mistake is to form the batch at the moment when it is allowed to start, and to let it then wait for the GPU. All requests that come in the meantime are left out, although there would be room for them.

This way of batching fits models that answer in one pass: classifiers, embeddings, rerankers. For language models, it is not enough. One answer has 10 tokens, another 1,000, and everybody would have to wait for the longest. There, requests [join and leave the batch at every token](inf-batch-continuous-batching).

## Afterwards

<details>
<summary>What are the two limits of dynamic batching?</summary>

The largest size of a batch, and the longest time that the first request in it waits for others.

</details>

<details>
<summary>Under heavy load, does the limit on waiting matter?</summary>

Hardly. While the GPU works on one batch, enough requests arrive to fill the next one.

</details>

<details>
<summary>Why is a batch of fixed members a bad idea for language models?</summary>

The answers have different lengths. The short ones are finished early, and their places stay empty until the longest is done.

</details>
