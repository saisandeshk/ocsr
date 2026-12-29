---
name: txn-interleavings
title: One seat left, two buyers, and every order in which it can go (race conditions)
tags: [databases, transactions, concurrency]
difficulty: Advanced
---

## Statement

A program that sells tickets has worked for a year. Then two people sit on the same seat. Both had looked at the same moment, both had seen one free seat, and both got it. To look for such an error by trying it out is hopeless, since it may show up once in a million times. But the programs are short. A computer can try *all* orders in which their steps may follow each other, and either find the one that goes wrong or be certain that there is none.

There is one dictionary `shared` that all programs see, and each program has a dictionary `own` for itself, empty at first. A *program* is a list of steps. A step is a function `step(shared, own)` that changes these two. If it returns `False`, it has to wait: it has changed nothing, and will be tried again later. At each moment, any of the programs that can go on may do its next step.

Write a function `explore(shared, programs)` that returns two dictionaries.

- The first one has an entry for each state of `shared` that is possible after all programs have come to their end. The key is the state as `tuple(sorted(shared.items()))`. The value is a *schedule* that leads there: a tuple with the number of the program for each step.
- The second one does the same for the states in which nobody can go on, though some program has not come to its end.

### Example

The first kind of buyer looks, and then takes the seat. The second kind does both in one step. The last two need two locks each, and take them in different orders.

```python
def look(shared, own):
    own["free"] = shared["free"]

def take(shared, own):
    if own["free"] > 0:
        shared["free"] = own["free"] - 1
        shared["sold"] += 1

def look_and_take(shared, own):
    look(shared, own)
    take(shared, own)

def lock(name):
    def step(shared, own):
        if shared[name]:
            return False
        shared[name] = 1
    return step

seats = {"free": 1, "sold": 0}
print(explore(seats, [[look, take], [look, take]])[0])
print(explore(seats, [[look_and_take], [look_and_take]])[0])
locks = [lock("a"), lock("b")], [lock("b"), lock("a")]
print(explore({"a": 0, "b": 0}, locks))
```

```text output
{(('free', 0), ('sold', 1)): (1, 1, 0, 0), (('free', 0), ('sold', 2)): (1, 0, 1, 0)}
{(('free', 0), ('sold', 1)): (1, 0)}
({}, {(('a', 1), ('b', 1)): (1, 1)})
```

With `look` and `take` there is an order that sells two tickets for one seat, and the schedule names it. In one step, it cannot happen. In the third line, each of the two holds one lock and waits for the other.

### Rules

- If several schedules lead to the same state, any of them is right.
- What is passed in stays as it is. A step may change the dictionaries that it gets, so give it copies.
- The values in the dictionaries are numbers, strings, `True`, `False` or `None`.
- Two programs with 40 steps each have more than $10^{23}$ schedules. If there are only a few thousand different states, the answer must come within a second.
- The number of a program is its place in the list. A program without steps is at its end from the beginning.

### Hints

<details>
<summary>Hint 1: what is a state?</summary>

What has to be known so that everything after it is determined? The shared dictionary is not enough.

</details>

<details>
<summary>Hint 2: never go on from the same state twice</summary>

It is a search in a graph. The nodes are states, and each program that can do a step gives one edge. Keep a set of the states that you have been in, and a list of those that you still have to look at. To put a dictionary into a set, turn it into a tuple of its pairs.

</details>

<details>
<summary>Hint 3: when is a state an end?</summary>

If none of the programs could do a step. Then there are two cases, and the places in the programs tell them apart.

</details>

## Theory

### How many orders are there?

Two programs with $n$ steps each: a schedule has $2n$ places, and one chooses $n$ of them for the first program. This gives

$$
\binom{2n}{n} \approx \frac{4^n}{\sqrt{\pi n}}
$$

For $n = 3$ it is 20, for $n = 10$ it is 184,756, and for $n = 40$ about $10^{23}$. But many orders lead to the same state. If the two programs work on different things, there are only $(n + 1)^2$ states, one for each pair of places. So one goes through the states and not through the schedules.

## Explanation

In a real database, the two buyers are two transactions, and the steps are single commands. What each protection does can be said in the terms of this problem:

- A command that checks and changes in one, `UPDATE ... SET free = free - 1 WHERE free > 0`, makes one step out of two.
- `SELECT ... FOR UPDATE` puts a lock before the first step, and the second buyer waits there.
- A version number that is compared when writing makes the second write fail, and the program begins again.

You can write each of them as a program and let the function decide. This is worth more than a test. A test shows that one order has gone well, and this shows that all of them do.

What it shows is only true for the steps that you have written down. If a step in your model is really two in the program, the error lies between them, and you will not see it. `count += 1` is a famous example: in most languages, it is a read, an addition and a write.

A search of this kind is called *model checking*. TLA+ and its checker TLC do the same thing with a language made for it. Amazon has written about errors that they found this way in their storage services, one of which needed 35 steps in a certain order. The enemy is always the number of states: with every program more, it is multiplied.

## Afterwards

<details>
<summary>What is a race condition?</summary>

An error that appears only in some of the orders in which the steps of several programs can follow each other. The most frequent form: one program decides because of a value that another one has changed in the meantime.

</details>

<details>
<summary>Name three ways to protect the last seat from being sold twice.</summary>

Check and change in a single command; lock the row before reading it; write only if a version number is still the one that was read, and begin again otherwise.

</details>

<details>
<summary>Why does one search through states and not through schedules?</summary>

The number of schedules grows exponentially with the length. Many of them lead to the same state, and from there everything goes on in the same way.

</details>
