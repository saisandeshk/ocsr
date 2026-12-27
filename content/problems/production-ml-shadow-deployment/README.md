---
name: production-ml-shadow-deployment
title: The new model watches, and answers nobody
tags: [deployment, monitoring]
difficulty: Beginner
---

## Statement

The new model was better in all tests. Will it also cope with real requests, with the strange ones too, at three in the morning? One way to find out without any risk is a *shadow*: each request goes to both models, the caller gets the answer of the old one, and the answer of the new one is only written down.

Write a class `Shadow(live, candidate)`. Both are functions from a request (a dictionary) to a number.

- Calling the object, `shadow(request)`, returns what `live` says about the request.
- `shadow.log` is a list with one entry per request, a dictionary with the keys `request`, `live`, `candidate` and `error`. `candidate` is the number that the new model gave, and `error` is `None`. If the new model raised an exception, `candidate` is `None`, and `error` is the name of the exception's class, such as `"KeyError"`.
- `shadow.report(tolerance)` returns a dictionary: `requests`, how many there were; `errors`, how many of them broke the candidate; and `agree`, the share of the *other* requests in which both numbers differ by at most `tolerance`. If there is no such request, `agree` is `None`.

### Example

```python
def live(request):
    return 2.0 * request["km"]

def candidate(request):
    return 2.1 * request["km"] + 5 * (request["hour"] < 6)

shadow = Shadow(live, candidate)
print([shadow({"km": 4, "hour": h}) for h in (3, 12, 18)], shadow({"km": 1}))
print(shadow.log[-1])
print(shadow.report(tolerance=1.0))
```

```text output
[8.0, 8.0, 8.0] 2.0
{'request': {'km': 1}, 'live': 2.0, 'candidate': None, 'error': 'KeyError'}
{'requests': 4, 'errors': 1, 'agree': 0.6666666666666666}
```

### Rules

- Whatever the candidate does, the caller must not notice. That holds for exceptions, and also for a candidate that *changes the request*: `live` sees the request as it came in, and so does the log, and the caller's own dictionary stays as it was.
- An exception in `live` goes on to the caller, as it would without a shadow. Then nothing is written into the log, and the candidate is not asked.
- Requests can hold lists and dictionaries of their own.

### Hints

<details>
<summary>Hint 1: who can see whose changes?</summary>

If all three get the same dictionary, a change by one is seen by the others. `copy.deepcopy` makes one of its own. `dict(request)` copies only the outer level.

</details>

<details>
<summary>Hint 2: only around the candidate</summary>

A `try` around both models would also hide the errors of the live one. How little can stand inside it?

</details>

## Theory

### What a shadow can tell, and what not

It shows how the candidate deals with real requests: whether it breaks, how long it takes, how often and where it disagrees with the old one. In the example, it disagrees at night. That is the place to look.

It does not show whether the candidate is *better*. For that you need the truth, and often the truth depends on the answer: whether a customer buys at a price is only known for the price that was shown. That takes a [real experiment with a small share of the visitors](production-ml-canary-deployment).

### Disagreement is a question

If two models agree on 99.9 % of the requests, the new one is hardly worth the trouble. If they agree on 60 %, one of the two is badly wrong. Look at the largest differences one by one. In most cases, one finds a feature that is computed in two different ways.

## Explanation

The order matters: first the live answer, then the shadow. If the live model fails, there is nothing to compare.

In a real service, the candidate runs *after* the answer was sent, or on a copy of the request in another process. In this form, a slow candidate would make every visitor wait. "The caller must not notice" includes the time.

`except Exception` is right here, although one rarely wants to catch everything. The point of a shadow is that any failure becomes a line in the log. `KeyboardInterrupt` is not an `Exception`, so Ctrl+C still works.

## Afterwards

<details>
<summary>What is a shadow deployment?</summary>

The new model gets every real request and its answers are only recorded. The callers get the answers of the old model.

</details>

<details>
<summary>What can a shadow not tell you?</summary>

Whether the new model leads to better results. Its answers never reach anybody, so their effect stays unknown.

</details>
