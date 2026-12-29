---
name: dtx-saga
title: Take back what was done, backwards (sagas)
tags: [distributed systems, transactions, recovery]
difficulty: Intermediate
---

## Statement

A trip needs a flight, a hotel and a car, from three companies. If there is no car, nobody wants to keep the flight. Within a single database, [a transaction](data-storage-transactions) would undo everything. But no database spans three companies, and a flight that is booked is visible to all at once.

A *saga* does the steps one after the other, and has for each one a second action that makes up for it: cancel the flight, cancel the hotel. If a step is refused, those that were done are taken back, the last one first.

The program that runs the saga can itself fall over at any moment. So it writes down what has happened, in a *log* that survives, and when it is started again, it goes on from there.

Write `run_saga(steps, log)`.

- `steps` is a list of triples `(name, do, undo)`. `do()` and `undo()` are calls without arguments. `do()` raises `Refused` if the step is not possible.
- `log` is a list of pairs. It is empty at the first start. After a call has succeeded, add one: `("done", name)`, `("refused", name)` after a refusal, or `("undone", name)`.

Return `True` if all steps are done, and `False` if everything was taken back.

### Example

There is no car. On the way back, the line to the hotel breaks down. The same call once more finishes the work.

```python
def book(name, works=True):
    def do():
        print("book", name)
        if not works:
            raise Refused

    return do


def cancel(name):
    def undo():
        print("cancel", name)
        if name == "hotel" and broken:
            broken.pop()
            raise ConnectionError

    return undo


broken, log = [True], []
trip = [(n, book(n, n != "car"), cancel(n)) for n in ("flight", "hotel", "car")]
try:
    run_saga(trip, log)
except ConnectionError:
    print("the program dies, and starts again")
print(run_saga(trip, log))
print(*[" ".join(entry) for entry in log], sep=", ")
```

```text output
book flight
book hotel
book car
cancel hotel
the program dies, and starts again
cancel hotel
cancel flight
False
done flight, done hotel, refused car, undone hotel, undone flight
```

The hotel is canceled twice. Nobody can know whether the first call got there before the line broke.

### Rules

- The steps are done in the order of the list, and taken back in the opposite order.
- A step that was refused is not taken back. There is nothing to take back.
- Any other exception, from `do` or from `undo`, is not caught. It goes on to the caller, and nothing is added to the log for this call.
- If the log is not empty, this is a new start. What the log calls done or undone is not called again. If it holds a refusal, no further step is tried, and the way back goes on.
- A saga that has ended does nothing more, and gives the same answer again.
- The names of the steps are all different. `Refused` is given.

### Hints

<details>
<summary>Hint 1: read the log first</summary>

Three things are enough to know where you are: which steps are done, which are undone, and whether one was refused. With an empty log, they are two empty sets and a "no".

</details>

<details>
<summary>Hint 2: one way for the first start and the later ones</summary>

Do not write a second function for the restart. Go through all steps from the beginning and skip those that are done. If nothing is refused, you arrive at the end. Otherwise go through all of them backwards and skip those that are not done, or already undone.

</details>

## Theory

### Why the log comes after the call

There are two orders, and a crash can come between the two actions.

- Log first, then call: after a crash, the log says "done", and the call may never have been made. The trip has no hotel, and nobody notices.
- Call first, then log: after a crash, the call was made, and the log does not know it. It is made once more.

A call too many can be made harmless, and a missing one cannot. So the second order is right, and every `do` and `undo` must be able to bear a repetition. The usual way is a number for each booking: "book number 4711" said twice is one booking. This is called *idempotent*.

### What a saga does not promise

Between the first step and the last, everybody can see the flight without a hotel. Somebody else may be refused a seat that is free again a minute later. A transaction hides such states, and a saga does not. It ends with all or nothing, but on the way it shows the parts.

## Explanation

The solution never asks whether it is starting or restarting. It computes from the log where it is, and an empty log is a place like any other. A program that has a special branch for the restart has a branch that is hardly ever tried.

`Refused` and all other errors are treated differently, and that is the most important line. "No room" is an answer. A broken line is no answer: the hotel may have booked or not. Whoever takes a broken line for a refusal leaves a booked room behind, because a refused step is not taken back.

What if an `undo` fails again and again? Then a saga has no way out: it can go neither forward nor back. So the undo steps have to be of a kind that must succeed at some time, and if one fails for too long, a person has to look at it.

Therefore one puts the steps in a clever order. First come those that can be taken back without trouble, then the one that decides, such as the payment, and last those that cannot be refused, such as the mail to the customer. A mail cannot be taken back.

The idea is from a paper of 1987, about long transactions in a single database. Workflow engines such as Temporal keep the log for you, and let you write the steps as an ordinary function.

## Afterwards

<details>
<summary>What does a saga do when a step is refused?</summary>

It takes back the steps that were done, in the opposite order, each with the action that makes up for it.

</details>

<details>
<summary>Why must every step of a saga be able to bear being called twice?</summary>

The program can crash after a call and before it has written the call into its log. After the restart it does not know about it, and calls again.

</details>

<details>
<summary>What does a transaction of a database promise that a saga does not?</summary>

That nobody sees the states in between. During a saga, everybody can see that the flight is booked and the hotel is not yet.

</details>
