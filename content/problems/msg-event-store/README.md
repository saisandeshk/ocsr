---
name: msg-event-store
title: The balance is not stored, only what has happened (event sourcing)
tags: [messaging, databases, architecture]
difficulty: Intermediate
---

## Statement

A table says that Ann has 70 euros. Why 70? When was it more? Has somebody changed the number by hand? The table does not know. Every `UPDATE` has thrown away what was there before.

One can do it the other way around, as bookkeepers have done for centuries. One stores only what has *happened*, and never changes it. The balance is then a result: add up all events. And whoever has a new question next year can ask it of the past, too.

`Event(kind, amount)` and the exception `Conflict` are given. `kind` is `"in"` or `"out"`.

Write a store, two functions and a view.

- `Store()` keeps the events of all accounts, in the order in which they came.
    - `read(account)` returns the list of the events of an account. It is empty for an unknown one.
    - `append(account, version, events)` appends events if the account has exactly `version` events at the moment. Otherwise somebody else was quicker, and it raises `Conflict` and changes nothing. It returns the new number of events.
    - `everything(after)` returns the list of all pairs `(account, event)` of all accounts in their order, without the first `after`.
- `balance(events)` returns the balance after these events.
- `withdraw(store, account, amount)` takes money out if there is enough and returns `True`, or returns `False` and stores nothing. If there is a conflict, it reads anew and decides anew.
- `View(store, change)` is a table that is computed from the events. `value` is a dictionary, at first empty. `catch_up()` calls `change(value, account, event)` for each event that the view has not processed yet, and returns the number of them.

### Example

```python
store = Store()
store.append("ann", 0, [Event("in", 100), Event("in", 20)])
print(withdraw(store, "ann", 50), withdraw(store, "ann", 80))
store.append("bob", 0, [Event("in", 30), Event("out", 10)])
print([balance(store.read("ann")[:n]) for n in range(4)])

def largest(value, account, event):
    value[account] = max(value.get(account, 0), event.amount)

view = View(store, largest)
print(view.catch_up(), view.value)
withdraw(store, "bob", 15)
print(view.catch_up(), view.value)
```

```text output
True False
[0, 100, 120, 70]
5 {'ann': 100, 'bob': 30}
1 {'ann': 100, 'bob': 30}
```

The history of Ann's balance was never stored, and is still there. The view was invented afterward and knows the past all the same. On the second call, it has only one event to process.

### Rules

- Amounts are positive whole numbers.
- `append` raises `Conflict` also if the list of new events is empty.
- The lists that `read` and `everything` return belong to the caller. If they are changed, the store does not notice.
- If `change` fails with an error, `catch_up` passes it on. The view then stands before this event and begins with it the next time.

### Hints

<details>
<summary>Hint 1: what does the version protect?</summary>

Two programs read the balance 100 at the same time, and both want to take out 80. Both decide "that is enough". The version makes sure that the decision of the second one is no longer valid.

</details>

<details>
<summary>Hint 2: how far is the view?</summary>

A view needs one more number beside its table. When exactly does it have to go up?

</details>

## Explanation

The two halves have names. The side that decides and writes knows only events. The side that answers questions has tables, made for exactly these questions, and there may be many of them. If the two are separate, this is called CQRS, command query responsibility segregation. The tables may be thrown away at any time and computed anew. In exchange, they lag behind a little. Somebody who has paid and looks at the overview at once may [not find the payment there](repl-read-your-writes).

The position of a view belongs into the same database as its table, and has to be changed in the same transaction. Otherwise a crash between the two leads to an event that is counted twice, or never.

With 10 events per account, adding up is nothing. With two million, it is too slow. Then one stores the balance from time to time together with the version, and adds up only from there on. Such a snapshot is only an aid. If it is wrong, one deletes it.

What people underestimate is that events stay forever. If the format of an event changes, the old ones are still there, and the code has to [understand both](enc-schema-evolution) for as long as the system lives. And an error cannot be erased. As in bookkeeping, a second event takes it back. Personal data that has to be deleted by law is a real problem here. One way out is to store it elsewhere, or encrypted with a key that can be thrown away.

It is not the right thing for everything. For the settings of a page, a table that is overwritten is enough. It pays off where the history is part of the matter: money, stock, bookings, medical records.

## Afterwards

<details>
<summary>What is stored in event sourcing, and where does the current state come from?</summary>

Only the events are stored, in their order, and never changed. The state is computed by applying all events of an account one after the other.

</details>

<details>
<summary>How does an event store prevent two decisions that were made from the same old state?</summary>

Whoever appends says how many events they had seen. If there are more by now, the store refuses, and the decision is made anew.

</details>

<details>
<summary>What can one do with a computed view that is not possible with the original table?</summary>

Throw it away and compute it anew, change its form, or add a new one that includes the whole past.

</details>
