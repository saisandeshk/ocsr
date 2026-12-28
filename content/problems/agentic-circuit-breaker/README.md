---
name: agentic-circuit-breaker
title: Stop asking a service that is down
tags: [reliability, state-machines]
difficulty: Intermediate
---

## Statement

A page asks a second service for recommendations. The service is down, and each request waits 30 seconds until it gives up. Soon all of the page's workers are waiting, and it is down as well, although it could do without the recommendations. A *circuit breaker* stands in front of the calls. After several failures in a row, it refuses further calls at once, without asking the service. After a pause, it lets a single one through to see whether the service is back.

Write a class `Breaker`.

- `Breaker(limit, pause, clock)`: `limit` is the number of failures in a row after which it refuses, `pause` the time for which it does so, and `clock()` gives the time in seconds.
- `call(work)` calls `work()` and returns its result, or passes on its error. If it refuses, it raises `Refused` without calling `work`. `Refused` is in the starter.

| State | What happens to a call | What comes next |
| --- | --- | --- |
| closed | `work` is called | after `limit` failures in a row: open |
| open | refused | when the pause is over: half open |
| half open | one call goes through as a trial, others are refused | the trial succeeds: closed. It fails: open, for a whole pause |

As with an electric circuit, *closed* means that the current flows.

### Example

Two failures are the limit. The breaker opens at second 1 and refuses until second 31.

```python
now = 0
breaker = Breaker(limit=2, pause=30, clock=lambda: now)

def service(answer):
    def work():
        print(now, "the service is asked")
        if answer is None:
            raise TimeoutError
        return answer
    return work

calls = [(0, None), (1, None), (2, "hi"), (30, "hi"), (31, "hi"), (32, "hi")]
for now, answer in calls:
    try:
        print(now, breaker.call(service(answer)))
    except Exception as error:
        print(now, type(error).__name__)
```

```text output
0 the service is asked
0 TimeoutError
1 the service is asked
1 TimeoutError
2 Refused
30 Refused
31 the service is asked
31 hi
32 the service is asked
32 hi
```

### Rules

- Every `Exception` that comes out of `work` is a failure. A success sets the count of failures back to 0.
- The pause begins when the failure has come back, not when the call began. When exactly `pause` seconds are over, the next call is the trial.
- A refused call is no failure, and it does not make the pause longer.
- `work` can take a while, and in this time, other calls can come. During a trial they are refused.

### Hints

<details>
<summary>Hint 1: what has to be remembered?</summary>

The number of failures in a row, and until when calls are refused. With these two, no variable for the state is needed.

</details>

<details>
<summary>Hint 2: only one trial</summary>

Between the start of the trial and its end, others have to be refused. Nobody knows yet for how long. Which time can you write down before you call `work`, so that everyone else is refused until you change it?

</details>

<details>
<summary>Hint 3: the failed trial</summary>

If the count of failures is only set back by a success, it is still at the limit during the trial. One failure more is then enough to open again.

</details>

## Theory

### What it saves

Let a service be down for an hour, and let the page get 20 requests per second, each of which waits 30 seconds. On average, $20 \cdot 30 = 600$ requests are waiting at any moment, more than most servers have workers for. With `limit` 5 and a pause of 30 seconds, there are 5 long waits at the beginning, and then one trial every 60 seconds, since the trial itself takes 30. All others get their answer within a millisecond, even if it is only "no recommendations today".

The service profits as well. When it starts again, it meets one request and not the whole crowd.

## Explanation

The breaker belongs to one service, and all calls to it share the same one. If each request makes its own breaker, none of them ever counts to the limit.

Failures *in a row* are the simplest rule. A service that fails for every second request never reaches 5 in a row, though it is in a bad state. Larger libraries, such as resilience4j for Java, count the share of failures among the last 100 calls, and open at 50 %. They can also count slow calls as failures.

Not every error speaks against the service. If it answers "there is no such user", it is alive. In a real breaker, one says which errors count.

It works well together with [trying again](agentic-retry-with-backoff). Trying again helps against errors that are over in a moment, and the breaker against those that stay. `Refused` should then not be among the errors that are tried again.

What does the caller do with a refusal? It needs a second-best answer: an older result from a cache, an empty list, or a clear message. If there is none, the breaker still helps, because the error comes at once.

## Afterwards

<details>
<summary>What are the three states of a circuit breaker?</summary>

Closed: calls go through. Open: they are refused. Half open: a single trial goes through and decides which of the two comes next.

</details>

<details>
<summary>Why is a quick error better than a long wait?</summary>

A waiting request holds a worker, a connection and memory. If all of them wait for a broken service, the caller goes down too.

</details>

<details>
<summary>What is the difference between retrying and a circuit breaker?</summary>

Retrying assumes that the error will pass soon. The breaker assumes that it will stay for a while, and stops asking.

</details>
