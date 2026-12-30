---
name: sys-lock-free-queue
title: A queue without a lock, checked in every order (Michael and Scott)
tags: [concurrency, lock-free, model checking]
difficulty: Mastery
---

## Statement

If a thread holds a lock and the system puts it to sleep, everybody waits. A *lock-free* structure has no such moment: whatever a thread was doing when it stopped, the others can go on. The price is that every step of the code can be followed by a step of somebody else. Nobody can check that by thinking. So you first write a program that tries all orders, and then the queue.

A thread is a generator function without arguments. It yields its requests to the shared memory, one by one, and gets the answer from `yield`. What it returns is its result. The memory is a dictionary, and the given function `perform(memory, request)` carries out a request:

- `("read", place)` gives the value at this place.
- `("write", place, value)` gives `None`.
- `("cas", place, old, new)`, *compare and swap*, writes `new` if `old` is still there, and gives `True`. Otherwise it changes nothing and gives `False`. Nobody can come in between.

Write three functions.

- `explore(memory, threads, limit=60)` runs the threads in every possible order, one request at a time, and returns the set of all outcomes. An outcome is the tuple of the results of the threads.
- `enqueue(node, value)` and `dequeue()` are generators for the operations of a queue. `node` is a new name that nobody else uses.

The queue is a chain. `(node, "value")` and `(node, "next")` are the places of a node, and `next` is `None` at the last one. The place `"head"` has the name of a node that has been used up already. The first value is in the node behind it. The place `"tail"` has the name of the last node, or, for a moment, of the last but one. The given function `empty_queue()` returns the memory of an empty queue: one node that has been used up.

### Example

Two threads put in a value each, and then take one out. Without `cas`, one of the values gets lost in some orders, and a thread finds the queue empty.

```python
def careless(node, value):
    yield "write", (node, "value"), value
    yield "write", (node, "next"), None
    tail = yield "read", "tail"
    yield "write", (tail, "next"), node
    yield "write", "tail", node

def worker(put, name):
    def program():
        yield from put(name, name)
        return (yield from dequeue())
    return program

for put in (careless, enqueue):
    outcomes = explore(empty_queue(), [worker(put, "a"), worker(put, "b")])
    print(put.__name__, len(outcomes))
    print(*sorted(outcomes, key=str))
```

```text output
careless 6
('a', 'b') ('a', None) ('b', 'a') ('b', None) (None, 'a') (None, 'b')
enqueue 2
('a', 'b') ('b', 'a')
```

### Rules

- `explore`: the order of the threads is free at each request, and everything between two requests of a thread belongs to the step before. A thread depends on nothing but the answers that it gets. So two situations are the same if the memory and all answers so far are the same, and each has to be looked at once. Two threads with 12 requests each have 2.7 million orders.
- If a thread has made `limit` requests and wants another one, raise a `RuntimeError`. All values in the memory can be put into a set. `memory` is not changed.
- `dequeue` returns the value, or `None` if the queue is empty. Values come out in the order in which their nodes got into the chain.
- Use only these places and requests. A node is never used a second time. Names and values can be anything except `None`, also 0.
- If a thread stops forever after any of its requests, another one can still finish its operation, in at most 40 requests of its own.

### Hints

<details>
<summary>Hint 1: a generator cannot be copied</summary>

To try two orders from the same situation, you would need the thread twice. But you can make a new one at any time, and send it all the answers that it got before. Then it stands where the old one stood.

</details>

<details>
<summary>Hint 2: which single step puts the node in?</summary>

One `cas` on the `next` of the last node, from `None` to the new node. If it fails, somebody else was faster, and you read everything again. The step that moves `"tail"` comes afterwards. What if the thread stops between the two?

</details>

<details>
<summary>Hint 3: help the others</summary>

If the node at `"tail"` has a `next` already, somebody has not finished. Do not wait. Move `"tail"` on yourself, with a `cas`, and start again. If that fails, somebody else has done it, which is as good. `dequeue` has to do the same if head and tail are the same node, and there is one behind it.

</details>

## Theory

### Why the search comes to an end

If a `cas` in the loop fails, some other thread has changed this place in between: it has put in a node, taken one out, or moved the tail. Each node gets in once, gets out once, and the tail moves on to it once. So all threads together can only fail a limited number of times. This is what *lock-free* means: in every order, somebody makes progress. With a lock, there is an order in which a thread asks forever whether the lock is free while the owner never gets to run. `explore` would go on without end, and that is what `limit` finds.

### The one moment

Each operation has one request at which it happens for everybody else at once. For `enqueue` it is the `cas` that hangs the node into the chain, for `dequeue` the `cas` that moves the head. All other steps are preparation or tidying up. Therefore the outcomes are exactly those of a queue whose operations cannot be interrupted, in some order. This property is called *linearizability*.

## Explanation

The checker needs a few thousand situations for two threads. A test on a real machine might run for hours before it hits the one order that fails, and it could never say that there is none. This holds for the sizes that you try, though, and not for all.

In `dequeue` the value has to be read *before* the head is moved. Afterwards the node behind the head counts as used up, and in a program that frees its nodes, it may be gone.

That is also the great simplification here: nodes are never used again. In C, a freed node can come back with the same address. A thread reads head = A and goes to sleep. Others take out A and B, and put in a new node that gets the address A. The thread wakes up, its `cas` finds A and succeeds, although everything behind it has changed. This is the *ABA problem*. The answer is a counter beside each pointer that grows with each change, or a rule for when memory may be freed. In Java the garbage collector solves it, since nobody can get an address that another thread still knows.

Michael and Scott published this queue in 1996. Java's `ConcurrentLinkedQueue` is built on it.

Lock-free is not the same as fast. If many threads want the same place, most of their `cas` fail, and the work is done again. A good lock is often as fast. What the lock cannot give is the promise about a thread that stops.

## Afterwards

<details>
<summary>What does compare and swap do?</summary>

It writes a new value only if the old one is still there, and says whether it did. No other thread can come between the look and the write.

</details>

<details>
<summary>Why does a thread in this queue move the tail for somebody else?</summary>

The other thread may have been stopped between its two steps. If everybody waited for it, one sleeping thread would block all, as with a lock.

</details>

<details>
<summary>What is the ABA problem?</summary>

A compare and swap succeeds because the same value is there again, although other things have changed in between. It happens when addresses are used again.

</details>
