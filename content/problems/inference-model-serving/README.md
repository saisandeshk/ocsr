---
name: inference-model-serving
title: "Which server gets the next request?"
tags: [serving, queues, latency]
difficulty: Intermediate
---

## Statement

Several copies of a model run side by side, and a load balancer hands each new request to one of them. A server handles its requests one after the other, in the order in which they came. If the requests are of very different length, the choice matters a lot: a short request can end up behind a long one while another server has nothing to do.

Write `assign_requests(requests, servers, policy)`. `requests` is a list of `(arrival, duration)`, sorted by arrival. It returns two lists with one entry for each request: the number of its server, from 0 to `servers - 1`, and the time when it is finished. There are three policies:

- `"round_robin"`: one server after the other, whatever happens. The first request goes to server 0.
- `"least_requests"`: the server with the fewest requests that are not finished at the time of the arrival, waiting ones included.
- `"earliest_free"`: the server that will be done first with everything it has. For this the balancer would have to know all durations.

A second function, `mean_latency(requests, finishes)`, returns the mean time from the arrival of a request to its end, a `float`.

### Example

Request 0 is long. Round robin gives the third request to the same server, and it waits behind the long one.

```python
requests = [(0, 10), (0, 1), (1, 1), (2, 1), (3, 1)]
for policy in ("round_robin", "least_requests", "earliest_free"):
    chosen, finishes = assign_requests(requests, 2, policy)
    print(policy, chosen, finishes, mean_latency(requests, finishes))
```

```text output
round_robin [0, 1, 0, 1, 0] [10, 1, 11, 3, 12] 6.2
least_requests [0, 1, 1, 1, 1] [10, 1, 2, 3, 4] 2.8
earliest_free [0, 1, 1, 1, 1] [10, 1, 2, 3, 4] 2.8
```

### Rules

- A server that has nothing to do starts at the moment of the arrival. A busy one starts when it is done with the requests before.
- With equal choices, the server with the lowest number gets the request. Servers that have nothing to do are equal, no matter which of them became free first.
- A request that is finished exactly at the arrival of the next one is finished.
- Any other policy is a `ValueError`. Without requests, the mean latency is 0.

### Hints

<details>
<summary>Hint 1: one number per server</summary>

What do you have to know about a server, to say when a new request on it will be finished?

</details>

<details>
<summary>Hint 2: count the open requests</summary>

You know when every request will be finished. How many of those on a server are still open at time `t`? Finish times on one server only grow.

</details>

<details>
<summary>Hint 3: the smallest, and then the lowest number</summary>

`min(range(servers), key=...)` returns the first of several equal ones. What is the key for each of the two policies?

</details>

## Explanation

The state of a server is one number: when it will be free. A new request starts at `max(arrival, free)`. The three policies differ only in which server they choose, so the choice is the only part with a case distinction.

Round robin needs no information and works well if all requests are alike. For language models they are not: one answer has 10 words, another 2000. `"earliest_free"` would be the best of the three, but nobody knows the durations in advance. Counting open requests is what a real balancer can do, and it comes close, because a server with a long request keeps it open.

For the count, the list of finish times of each server is kept, and those in the past are dropped from its front. Each one is added once and dropped once.

A balancer that has old information can make things worse: all requests of a moment go to the one server that looked empty. A cheap way out is to pick two servers at random and take the better one of the two. For language models, the number of requests is not a good measure of the load either. What counts are the words in the queue and the free [KV cache](inf-kv-paged-attention), and a server that already knows the [beginning of the prompt](inf-kv-prefix-cache) should be preferred.

nginx has `least_conn` for the second policy, and round robin is its default.

## Afterwards

<details>
<summary>When is round robin a bad choice?</summary>

If requests differ a lot in length. Short ones then wait behind long ones, while other servers are idle.

</details>

<details>
<summary>What does a load balancer look at that does not know the durations?</summary>

The number of open requests on each server. A long request stays open and so makes its server look busy.

</details>
