---
name: agentic-retry-with-backoff
title: Try again, but not all at once
tags: [reliability, networking, randomness]
difficulty: Intermediate
---

## Statement

Most errors in a network are gone a moment later: a connection was cut, a server was restarting. So programs try again. But if a server fails under too much load, and a thousand clients all try again after one second, they bring it down a second time. Two things help. Each client waits longer after every failure, and each one waits a *random* time, so that they do not come back together.

Write `retry(work, tries, base, cap, sleep, rng)`. It calls `work()` and returns its result. If the call fails with a `ConnectionError` or a `TimeoutError`, it waits and calls again, up to `tries` calls in total. The waiting time after failure number $k = 0, 1, 2, \dots$ is a random number between 0 and

$$\min(\text{cap},\ \text{base} \cdot 2^k)$$

in which every value is equally likely. If the last try fails too, its error goes on to the caller.

`sleep(seconds)` waits, and `rng` is a `random.Random`. Both are passed in, so that a test does not have to wait.

### Example

The first two calls fail. The waits are at most 1 and 2 seconds long.

```python
import random

answers = iter([TimeoutError("no answer"), ConnectionError("refused"), "hello"])

def work():
    answer = next(answers)
    if isinstance(answer, Exception):
        raise answer
    return answer

waits = []
rng = random.Random(7)
print(retry(work, tries=5, base=1.0, cap=20.0, sleep=waits.append, rng=rng))
print([round(seconds, 2) for seconds in waits])
```

```text output
hello
[0.32, 0.3]
```

### Rules

- Any other error goes on at once, without a wait and without another try.
- After the last try, there is no wait.
- `tries` is at least 1.
- All chance comes from `rng`, with one draw for each wait.

### Hints

<details>
<summary>Hint 1: the shape of the loop</summary>

There are `tries` calls, but one wait less. So the last call is different from the others. Which question do you ask in the `except`, before you wait?

</details>

<details>
<summary>Hint 2: pass the error on</summary>

A bare `raise` inside of `except` raises the same error again, with its whole story.

</details>

## Theory

### How long it can take

Without the cap, the limits are $b, 2b, 4b, \dots$ With $n$ tries there are $n - 1$ waits, and together they are at most

$$b + 2b + \dots + 2^{n-2}\, b = (2^{n-1} - 1)\, b$$

On average it is half of that. With 5 tries and $b = 1$, that is at most 15 seconds, and 7.5 on average. The cap keeps a client from waiting for hours after many failures.

### What chance does to a crowd

A thousand clients fail at the same moment. If all wait exactly 1, 2 and 4 seconds, the server sees a thousand requests at second 1, a thousand at second 3 and a thousand at second 7, with silence in between. The waits have grown, but the peaks are as high as before. If each one waits a random time between 0 and 4 seconds, about 250 come per second. The same number of requests is spread over the whole time.

## Explanation

Only errors that can pass are worth another try. A `ValueError` for a wrong argument will come again, however long one waits. In HTTP, the codes 429, 502, 503 and 504 are usually tried again, and 400, 401 and 404 are not. If the server says how long to wait, in the header `Retry-After`, one follows that.

Trying again is only safe if the work may be done twice. After a `TimeoutError`, nobody knows whether the server has done it. For a payment, one needs a [key that makes it count once](agentic-state-idempotent-execution).

The range begins at 0 and not at half of the limit. This is known as *full jitter*. Amazon compared several variants in a simulation, and the full one kept both the number of calls and the time low.

Retries multiply. If a page calls a service, the service calls another, and that one a database, and each tries 3 times, the database gets up to 27 requests for one page. So one level alone should try again. And if an error does not pass, trying again does harm however long the waits are. Then a [circuit breaker](agentic-circuit-breaker) stops the calls.

## Afterwards

<details>
<summary>Why does a client wait a random time before it tries again?</summary>

Many clients fail at the same moment. With fixed waits, they would all come back at the same moment.

</details>

<details>
<summary>Which errors should not be tried again?</summary>

The ones that come from the request itself, such as a wrong argument or a missing permission. They will not go away.

</details>

<details>
<summary>What must hold for the work if it is tried again after a timeout?</summary>

Doing it twice must have the same effect as doing it once, because the first try may have succeeded.

</details>
