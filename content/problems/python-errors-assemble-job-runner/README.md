---
name: python-errors-assemble-job-runner
title: Try again, but not forever
tags: [python, errors, robustness]
difficulty: Intermediate
---

## Statement

A server does not answer, and a second later it does. A file is locked, and then it is free. Such errors go away by themselves, and a program that runs overnight should wait and try again. Other errors stay: a wrong password is still wrong at the tenth try. Whoever repeats these only loses time, and whoever repeats forever never finds out.

Write `retry(function, attempts, on, wait=1.0, sleep=time.sleep)`.

It calls `function()` and returns its result. If an error comes that is of one of the kinds in `on` (a class or a tuple of classes), it waits and tries again, up to `attempts` times in total. The first wait takes `wait` seconds, and each further one twice as long as the one before. All other errors come out at once.

If the last try fails too, it raises a `GaveUp`. This error has the number of tries as `attempts`, and the last error as its cause.

`sleep` is the function that waits. A test can hand over one that only writes down the seconds.

### Example

```python
answers = iter([TimeoutError("slow"), TimeoutError("slow"), "the data"])

def ask():
    answer = next(answers)
    if isinstance(answer, Exception):
        raise answer
    return answer

waits = []
print(retry(ask, attempts=5, on=TimeoutError, sleep=waits.append), waits)

def never():
    raise TimeoutError("still slow")

try:
    retry(never, attempts=3, on=TimeoutError, sleep=waits.append)
except GaveUp as problem:
    print(problem.attempts, repr(problem.__cause__))
```

```text output
the data [1.0, 2.0]
3 TimeoutError('still slow')
```

### Rules

- After the last try, it does not wait any more.
- `attempts` is at least 1, otherwise raise a `ValueError`.
- A result such as `None` or 0 is a result, not a failure.

### Hints

<details>
<summary>Hint 1: how often do you wait?</summary>

With four tries there are three waits between them. Which try must not be followed by one?

</details>

<details>
<summary>Hint 2: only these errors</summary>

`except on as problem:` works with a variable, whether it holds one class or a tuple. All others pass by themselves.

</details>

<details>
<summary>Hint 3: the last error</summary>

The name behind `as` exists only inside of the `except`. Raise the `GaveUp` there, with `from problem`.

</details>

## Theory

### Why each wait is longer

If a server is overloaded and a thousand programs ask again after exactly one second, they are what keeps it down. With 1, 2, 4, 8 seconds, the load falls quickly, and a short disturbance is still survived at once. This is called *exponential backoff*. Often a little chance is added to each wait, the *jitter*, so that not all come back at the same moment.

### What may be repeated

Repeating is harmless for a question. It is not for an order: if the server has carried out a payment and only the answer got lost, a second try pays twice. What can be done twice with the same effect as once is called *idempotent*. For everything else, the request needs a number by which the server recognizes a repetition.

## Explanation

`sleep` as a parameter is a small thing with a large effect. The tests check the waits without waiting, and they do not have to replace anything inside of the module.

`raise GaveUp(attempts) from problem` keeps the reason. A message that only says "gave up after 5 attempts" makes somebody search for hours for what a line above would have told them.

A `return` in the `try` ends the function at the first success. There is no need for a variable that remembers whether it worked.

With an `on` of `Exception`, the function would also repeat a typing mistake in the code, five times and with growing waits. Name the errors that go away by themselves: `TimeoutError`, `ConnectionError`. The package `tenacity` offers all of this as a decorator.

## Afterwards

<details>
<summary>Which errors are worth a second try?</summary>

Those that can go away by themselves, such as a timeout or a lost connection. A wrong password or a mistake in the code stays.

</details>

<details>
<summary>Why does one wait twice as long after each failed try?</summary>

To give an overloaded server room, while a short disturbance is still survived quickly.

</details>

<details>
<summary>When is it dangerous to repeat a request?</summary>

When it changes something, such as a payment. The first one may have worked, and only its answer got lost.

</details>
