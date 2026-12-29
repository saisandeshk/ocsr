---
name: dtx-two-phase-commit
title: All or nothing, and a machine that falls over (two-phase commit)
tags: [distributed systems, transactions, recovery]
difficulty: Advanced
---

## Statement

30 go from one account to another, and the two accounts lie on two machines. If only one of them does its part, money is lost or made. Any machine can fall over at any moment, also between the two.

*Two-phase commit* asks first and acts later. A *coordinator* asks every machine: can you promise to do this? A machine that says yes gives up its right to say no, and that has to hold after a crash too. So it writes the promise into its log *before* it answers. If all have said yes, the coordinator writes its decision into a log of its own. From this moment on the transaction has happened, whoever falls over. Then it tells the machines.

A log is a list to which entries are only added. After a crash, the logs are all that is left.

Write the class `Shard`, one machine with a part of the data:

- `Shard(log)` is the machine as its log says. An empty log means an empty machine. `data` is the dictionary with what has been committed, and `log` is the list that was passed in.
- `prepare(tx, writes)` asks for a promise. `tx` is the name of a transaction, and `writes` is a dictionary. If one of its keys belongs to another promise that is still open, return `False` and change nothing. Otherwise add `("prepared", tx, writes)` to the log and return `True`. The data stay as they are.
- `finish(tx, commit)` ends an open promise. Add `("committed", tx)` to the log and do the writes, or add `("aborted", tx)` and forget them.
- `in_doubt()` is the list of the transactions with an open promise, the oldest first.

And two functions, where `shards` is a dictionary from names to machines, and `log` is the coordinator's:

- `transact(tx, work, shards, log)`: `work` says for each machine which writes it has to do. Ask them in this order, up to the first no. If all have said yes, add `("commit", tx)` to `log`. Then tell the end to every machine in `work`. Return whether the transaction was committed.
- `recover(shards, log)`: ends every promise that is still open. If the coordinator's log holds the decision, commit it. Otherwise abort it.

### Example

The coordinator falls over right after the first machine was told. The second one is started again with nothing but its log.

```python
logs, own = {"north": [], "south": []}, []
shards = {name: Shard(log) for name, log in logs.items()}
transact("t1", {"north": {"ann": 100}, "south": {"bob": 100}}, shards, own)

shards["north"].prepare("t2", {"ann": 70})
shards["south"].prepare("t2", {"bob": 130})
own.append(("commit", "t2"))
shards["north"].finish("t2", True)

shards = {name: Shard(log) for name, log in logs.items()}
print(shards["north"].data, shards["south"].data, shards["south"].in_doubt())
print(shards["south"].prepare("t3", {"bob": 0}))
recover(shards, own)
print(shards["south"].data, shards["south"].in_doubt())
```

```text output
{'ann': 70} {'bob': 100} ['t2']
False
{'bob': 130} []
```

30 are missing for a while, and the machine knows that something is open. It cannot decide alone, and until it hears more, nobody else gets Bob's account.

### Rules

- The entry goes into the log first, and then the change is made. A crash may come right after any entry, or right before it.
- `finish` for a transaction without an open promise does nothing, and adds nothing. The coordinator may say the same thing twice.
- A promise that is open in the log is open again after the start, and its keys are taken.
- The start adds nothing to the log.
- A machine is asked at most once about each transaction.
- When a transaction is aborted, the coordinator writes nothing.
- The dictionaries that are passed in are not changed, and changing them later changes nothing here.

### Hints

<details>
<summary>Hint 1: one dictionary is enough</summary>

Keep the open promises as a dictionary from the transaction to its writes. Which keys are taken? Which transactions are in doubt? Both can be read from it, so nothing else has to be kept in step.

</details>

<details>
<summary>Hint 2: the start is a replay</summary>

Go through the log from the beginning and do to `data` and to the promises what was done then. If the change itself is a small function of its own, without any writing to the log, `finish` and the start can both use it.

</details>

<details>
<summary>Hint 3: after no</summary>

If the second machine says no, the first one has promised already and must be told. And a machine that was never asked can be told as well, because `finish` does nothing there.

</details>

## Theory

### One moment decides

For whom did the crash come too early, and for whom too late? The transfer writes five entries:

| entry | log | what happens if this was the last one |
| --- | --- | --- |
| 1 | north: prepared | abort |
| 2 | south: prepared | abort |
| 3 | coordinator: commit | commit |
| 4 | north: committed | commit |
| 5 | south: committed | commit |

Before the third entry, nobody can have done anything that cannot be forgotten. After it, all promises are safely on disk, so everything can still be done. All or nothing on many machines has become the question of whether *one* entry was written on *one* machine. That is the whole idea.

### No machine can decide alone

Take a machine that has promised and hears nothing more. May it give up after a minute? No: perhaps the decision was to commit, and another machine has already done its part. May it commit? No: perhaps another one said no. It must wait, and its keys stay locked. The method is therefore called *blocking*. If the coordinator's disk is lost, somebody has to decide by hand.

## Explanation

The data and the promises are always computed from the log in the same way, at the start and during the work, by `_settle`. So the two cannot drift apart.

If the coordinator's log says nothing about a transaction, `recover` aborts. That is right, because the coordinator writes its decision before it tells anybody. No entry means that nobody can have committed. This saves an entry for every transaction that fails, and is called *presumed abort*.

A frequent mistake is to add `prepared` after the answer, or to keep the promise only in memory. Then everything works until a machine restarts between yes and the end. It has forgotten its promise and refuses to do its part, and the others have done theirs.

`recover` here runs when no transaction is on its way. In a real system, a machine in doubt asks the coordinator again and again.

The price is time: two rounds of messages, and a disk write in each, while the keys are locked. Spanner and CockroachDB keep the method and remove its weak spot: coordinator and shards are each a *group* of machines that agree on their log by consensus. A group survives the loss of a member, so the wait ends by itself. PostgreSQL has `PREPARE TRANSACTION` for a coordinator outside of the database.

## Afterwards

<details>
<summary>At which moment has a transaction under two-phase commit happened?</summary>

When the coordinator has written its decision into its log. Before that it can only be aborted, and afterwards it will be committed everywhere, whoever falls over.

</details>

<details>
<summary>What does a machine promise when it says yes, and what must it do before?</summary>

That it can still commit after a crash, and that it will not decide alone any more. Before it answers, it writes the promise and the new values into its log.

</details>

<details>
<summary>Why is two-phase commit called blocking?</summary>

A machine that has promised and hears nothing from the coordinator can neither commit nor abort. Its keys stay locked until the coordinator is back.

</details>
