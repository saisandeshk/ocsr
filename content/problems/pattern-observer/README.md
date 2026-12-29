---
name: pattern-observer
title: Somebody unsubscribes while the list is being called (observer)
tags: [design-patterns, software-engineering]
difficulty: Intermediate
---

## Statement

A door reports that it was opened. A light, an alarm and a log want to know about it, and next year perhaps a camera. The door should not know any of them. So it keeps a list, and whoever is interested enters a function there. This is four lines of code, and it works until one of these functions does something unexpected. It removes itself from the list. It adds somebody. It fails. Or it makes the door report something new, while the old report is still on its way.

Write the class `Publisher`.

- `subscribe(handler)` enters a function that is called with each event. It returns a function without arguments that ends this subscription.
- `publish(event)` calls all handlers in the order in which they were subscribed.

### Example

```python
door, seen = Publisher(), []

def once(event):
    seen.append(f"once: {event}")
    stop()

def alarm(event):
    seen.append(f"alarm: {event}")
    if event == "open":
        door.publish("ringing")

stop = door.subscribe(once)
door.subscribe(alarm)
door.subscribe(lambda event: seen.append(f"log: {event}"))
door.publish("open")
door.publish("closed")
print(*seen, sep="\n")
```

```text output
once: open
alarm: open
log: open
alarm: ringing
log: ringing
alarm: closed
log: closed
```

The first handler ends its own subscription, and still nobody is skipped. The alarm causes a second event during the first one. The log gets both in the right order all the same.

### Rules

- An event goes to everybody who is subscribed when its distribution begins. Whoever is added during the distribution gets only the following events. Whoever is removed during it before their turn is not called anymore.
- If a handler calls `publish`, the new event waits until the current one has gone to everybody, and this inner call returns at once. So all handlers see all events in the same order.
- If a handler fails with an exception, all others are called nevertheless. At the end, when no event is waiting anymore, the outermost `publish` raises an `ExceptionGroup` with all exceptions, in the order in which they occurred. After that, the publisher works as before.
- The same function can be subscribed several times, and is then called several times. Each subscription is ended on its own. To end one twice does no harm.

### Hints

<details>
<summary>Hint 1: a list that changes while you walk over it</summary>

If you remove the second element while a loop stands at it, the third one moves up and is skipped. Walk over a copy. But a copy also contains those who have been removed in the meantime.

</details>

<details>
<summary>Hint 2: which subscription is meant?</summary>

If the same function is entered twice, it is not enough to say which *function* should go. Give each subscription something of its own, such as a number.

</details>

<details>
<summary>Hint 3: a publish within a publish</summary>

Put each event into a queue first. If somebody is already at work on the queue, there is nothing else to do. Otherwise you are the one who works until it is empty.

</details>

## Explanation

Without the queue, the log in the example would see "ringing" first and then "open". The inner call would go to everybody before the outer one has reached the log. This is the most unpleasant one of the four cases, because each handler on its own is right, and it depends on the *order of subscribing* who sees what. Many libraries document it as a known oddity.

What should happen to the errors is a decision. If the first exception ends the distribution, the alarm does not ring because the light is broken. If the errors are swallowed, nobody ever finds out that the light is broken. To call all and report all afterward is one of the few answers that loses nothing.

The returned function is a small thing with a large effect. If one has to say `unsubscribe(handler)`, one needs the very same function object again, and with an anonymous function one does not have it.

The most frequent trouble with this pattern in practice is the forgotten subscription. As long as a function is in the list, everything it refers to stays in memory. A window that was closed long ago still gets events and still does something. So every subscription needs somebody who is responsible for ending it.

And there is a price that one pays for the loose coupling. In the code of the door, one does not see what happens when it opens. If the handlers are on other machines, the same questions come back, only harder: [an event that arrives twice](msg-outbox), [an answer before the question](clock-causal-delivery), a receiver that is off right now.

## Afterwards

<details>
<summary>What goes wrong if a handler removes itself while a loop runs over the list of handlers?</summary>

All after it move up by one place, and the loop skips the next one. So the loop needs a copy of the list.

</details>

<details>
<summary>Why should an event that a handler publishes wait until the current one has gone to everybody?</summary>

Otherwise those further back in the list see the new event before the old one.

</details>

<details>
<summary>What is a forgotten subscription, and why does it do harm?</summary>

A handler that was never removed although nobody needs it anymore. It is still called, and everything that it refers to stays in memory.

</details>
