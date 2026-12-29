---
name: msg-outbox
title: The order is saved, and nobody hears of it (the outbox)
tags: [databases, messaging, distributed-systems]
difficulty: Intermediate
---

## Statement

A shop writes an order into its database and then sends a message to the warehouse. If the program dies between the two, there is an order that is never delivered. If it sends first and saves afterward, the warehouse may get an order that does not exist. No order of the two steps is right, because they go to two different systems, and a crash can come between any two steps.

The way out is to write to one system only. The message goes into a table of the same database, the *outbox*, in the same transaction as the order. Another program, the *relay*, carries the messages from there to the warehouse. It can be killed at any time too, so a message may arrive twice, and the warehouse has to notice that.

A `Database` consists of dictionaries with names. `with database.transaction() as tables:` gives you a copy of them to work on, `tables["orders"]` for example. If the block ends normally, all changes become valid in one step. If an error leaves the block, none of them does. A crash is the exception `Crash`, and it can come from any call of `transaction` or `send`.

Write three functions.

- `place(shop, number, item, count)` saves an order: `tables["orders"][number] = (item, count)`. It also puts the same pair into `tables["outbox"]` under the same number. If there is an order with this number already, nothing changes.
- `relay(shop, send)` calls `send(number, message)` for each message in the outbox, in the order in which they were put in, and removes each one from the outbox after it was sent.
- `receive(warehouse, number, message)` takes `count` pieces of `item` out of `tables["stock"]`. If this number has been dealt with before, nothing changes. The numbers of the past are the keys of `tables["seen"]`.

### Example

The relay is killed right after its first message. It is started again and sends this message a second time.

```python
shop = Database(orders={}, outbox={})
warehouse = Database(stock={"tea": 100}, seen={})
place(shop, 1, "tea", 5)
place(shop, 2, "tea", 20)

calls = []

def send(number, message):
    calls.append(number)
    receive(warehouse, number, message)
    if len(calls) == 1:
        raise Crash

for _ in range(2):
    try:
        relay(shop, send)
    except Crash:
        print("crash, still to be sent:", shop.look("outbox"))
print(calls, warehouse.look("stock"))
```

```text output
crash, still to be sent: {1: ('tea', 5), 2: ('tea', 20)}
[1, 1, 2] {'tea': 75}
```

### Rules

- `send` is never called inside a transaction. It may take long, and nothing should be held open while it does.
- A message leaves the outbox only after `send` has returned.
- After a crash, `relay` is called again and goes on with what is in the outbox. A message is sent again only if the crash came between its `send` and its removal.
- Nothing is remembered outside the two databases.
- `Crash` is not caught in any of the three functions.

### Hints

<details>
<summary>Hint 1: how many transactions does each function need?</summary>

`place` changes two tables, and it must not happen that only one of them is changed. The same is true of `receive`. In `relay`, a transaction can hold no more than the removal of a single message. Why not of all of them?

</details>

<details>
<summary>Hint 2: what is in the outbox?</summary>

`shop.look("outbox")` gives a copy. You can go through it while you change the real one.

</details>

## Explanation

Look at what each part promises. The database promises that the order and the message are there together or not at all. The relay promises that every message is sent *at least* once: as long as it is in the outbox, somebody will try again. The warehouse promises that the second time has no effect. Together this looks as if each message had arrived exactly once, though no single part can promise that.

Could the relay remove the message first and send it then? Then a crash between the two steps loses the message. This is *at most* once, and it is the right choice only for things that may get lost, such as a number on a screen that is renewed every second.

In `receive`, it is tempting to note the number in a separate step, before or after the change of the stock. A crash between them makes it wrong in one of the two directions. Both belong into one transaction, which is only possible if the note is kept *in the database that is changed*. If the effect is an e-mail, there is no such transaction, and one has to live with a rare second e-mail.

In a real system, the table with the numbers would grow without end. One keeps them for some days, longer than any message can be on its way. Instead of asking the outbox again and again, one can also read the changes from the [log that the database writes anyway](dbwal-two-rules). This is called change data capture, and Debezium is a well-known program for it.

The order of messages is kept as long as there is only one relay. With two of them, message 2 can arrive before message 1.

## Afterwards

<details>
<summary>What is the problem with writing to a database and then sending a message?</summary>

There are two systems and no common transaction. A crash between the two steps leaves one of them without the news, whichever comes first.

</details>

<details>
<summary>How does an outbox solve this, and what is left to do for the receiver?</summary>

The message is stored in the same transaction as the change, and another program sends it later, again and again until it works. So the receiver can get it twice and must recognize the second one.

</details>

<details>
<summary>Why must the receiver note the number of the message in the same transaction as its effect?</summary>

Otherwise a crash in between leaves an effect without a note, and it is repeated, or a note without an effect, and it is lost.

</details>
