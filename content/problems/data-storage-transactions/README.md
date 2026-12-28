---
name: data-storage-transactions
title: All of it or nothing (transactions)
tags: [databases, transactions, context-managers]
difficulty: Advanced
---

## Statement

A payment takes 50 from one account and adds 50 to another. If the program fails between these two steps, 50 are gone. A *transaction* makes one step out of several: either all of its changes hold, or none. The trick is a list. Before each change, the store writes down what was there before. If something goes wrong, it reads the list backward and puts everything back.

Write a class `Store`.

- `read(key)` returns the value of the key. `write(key, value)` sets it, and `delete(key)` removes the key. A key that is not there is a `KeyError` in `read` and `delete`.
- `transaction()` is used with `with`. If the block ends normally, all changes in it stay. If an error leaves the block, all of them are undone, and the error goes on to the caller.

Transactions can be nested. If an error leaves the inner block and is caught in the outer one, only the changes of the inner block are undone.

### Example

The second payment fails when it reads the account of Bob, which does not exist. By then, Ana's 50 have already been taken off.

```python
bank = Store()
bank.write("ana", 100)
bank.write("ben", 20)

def pay(source, target, amount):
    with bank.transaction():
        bank.write(source, bank.read(source) - amount)
        bank.write(target, bank.read(target) + amount)

pay("ana", "ben", 30)
try:
    pay("ana", "bob", 50)
except KeyError as error:
    print("no account", error)
print(bank.read("ana"), bank.read("ben"))
```

```text output
no account 'bob'
70 50
```

### Rules

- Undone means: exactly as before. A key that was new is gone again, and a deleted one is back.
- Inside a transaction, `read` sees the changes that were already made in it.
- Outside of a transaction, each change holds at once.
- If the outer transaction fails, the changes of its inner ones are undone as well, also if they ended normally.
- A transaction costs as much as what it changes, however large the store is. So do not copy the store.
- The values are never changed in place, only replaced.

### Hints

<details>
<summary>Hint 1: what to write down</summary>

One entry for each change: the key and its old value. For a key that was not there, there is no old value. `None` will not do as a sign for that, since it can be a value.

</details>

<details>
<summary>Hint 2: in which direction?</summary>

A key goes from 1 to 2 to 3, and the list says 1, then 2. What comes out if you undo from the front? And what if you undo from the end?

</details>

<details>
<summary>Hint 3: with</summary>

`@contextmanager` from `contextlib` turns a generator into something for `with`: what stands before the `yield` happens at the start of the block, what stands after it at the end. An error in the block comes out of the `yield`. For the nested ones, remember how long the list was at the start.

</details>

## Theory

### Undo in reverse

Let the changes be $c_1, c_2, \dots, c_n$, and let $u_i$ be the step that takes $c_i$ back. Directly after $c_n$, the step $u_n$ leads to the state before $c_n$. That is the state directly after $c_{n-1}$, and so on:

$$u_1(u_2(\dots u_n(\text{state}) \dots)) = \text{state before } c_1$$

Every $u_i$ is only right in the state directly after $c_i$. That is why the order has to be reversed.

### Nested transactions

They need no list of their own. The inner transaction notes the length of the list when it begins. If it fails, everything after this mark is undone. If it ends well, its entries stay in the list, because the outer one may still fail. Only when the outermost one ends well can the list be thrown away.

## Explanation

There is a second way: write the changes into a separate dictionary, and copy them into the store at the end. Then a failure costs nothing, but each `read` has to look in several places. Databases have chosen differently as well. InnoDB, the engine of MySQL, writes in place and keeps the old values in an undo log, as here. PostgreSQL leaves the old row where it is and writes the new version next to it. To undo, it only has to note that the transaction has failed. It pays for that later, when `VACUUM` cleans up the old versions.

In SQL, the outer block is `BEGIN … COMMIT`, or `ROLLBACK`, and the inner one is `SAVEPOINT … RELEASE`, or `ROLLBACK TO`.

All or nothing is the A in ACID, for *atomicity*. Two more things are missing here. If the power fails in the middle, the list in memory is lost along with everything else. For that, a database writes its log to the disk *before* it changes the data. And if several programs use the store at the same time, one could see the 50 missing while the other is still at work. Keeping them apart is called *isolation*.

## Afterwards

<details>
<summary>What does atomicity mean for a transaction?</summary>

All of its changes hold, or none of them does. There is no state in between that stays.

</details>

<details>
<summary>Why is an undo log read backward?</summary>

Each entry leads back to the state directly before its change. If a key was changed twice, only the reverse order ends at the first value.

</details>

<details>
<summary>What is a savepoint?</summary>

A mark inside a transaction. One can undo everything after it without giving up what came before.

</details>
