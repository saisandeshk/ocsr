---
name: agentic-state-idempotent-execution
title: Pay once, even if asked twice (idempotency)
tags: [transactions, reliability, sql]
difficulty: Advanced
---

## Statement

A program sends a payment, and the connection breaks before the answer comes. Has the money been sent or not? It cannot know. If it does nothing, the payment may be missing. If it tries again, it may pay twice. The way out is a key. The program thinks up a random text for *this* payment and sends it along, and with each new try it sends the same one. The server remembers which keys it has seen and what it has answered.

Write `once(db, key, request, work)`. `db` is a connection of `sqlite3`.

- If the key is new, it calls `work(db)`, which changes the database and returns an answer. It stores the key, the request and the answer in the table `answers`, and returns the answer.
- If the key is there already with the same request, it returns the stored answer, and `work` is not called.
- If the key is there with *another* request, it raises a `ValueError`.

The work and its entry in `answers` belong together. Either both are in the database afterward, or neither is.

### Example

The first payment is sent twice, with the same key. The third call has a new key.

```python
db = new_db()

def pay(name, cents):
    def work(db):
        insert = "INSERT INTO payments (name, cents) VALUES (?, ?)"
        return {"payment": db.execute(insert, (name, cents)).lastrowid}
    return work

request = {"to": "Ana", "cents": 500}
print(once(db, "k-81f3", request, pay("Ana", 500)))
print(once(db, "k-81f3", request, pay("Ana", 500)))
print(once(db, "k-02bb", request, pay("Ana", 500)))
print(db.execute("SELECT * FROM payments").fetchall())
```

```text output
{'payment': 1}
{'payment': 1}
{'payment': 2}
[(1, 'Ana', 500), (2, 'Ana', 500)]
```

### Rules

- The table `answers` has the columns `key`, `request` and `answer`, all of them texts. The request and the answer are stored as JSON. `new_db` in the starter creates it.
- `request` is a dictionary. The order of its entries does not matter.
- If `work` raises an error, or if the answer cannot be written as JSON, the error goes on to the caller. The database is then as before, and the key counts as new.
- An answer can also be `None`.
- When `once` returns, everything is committed. `work` does not commit.

### Hints

<details>
<summary>Hint 1: together or not at all</summary>

`with db:` makes a transaction out of a block: it commits at the end, and if an error leaves the block, it takes everything back. What has to be inside?

</details>

<details>
<summary>Hint 2: is the key there?</summary>

`fetchone()` returns `None` if there is no row. That is not the same as a row in which the answer `null` stands.

</details>

<details>
<summary>Hint 3: the same request</summary>

`json.dumps(request, sort_keys=True)` gives the same text for the same content, whatever the order of the entries is.

</details>

## Theory

### Three moments of a failure

A connection can break at three moments, and for the program they all look the same:

| The failure comes | Has the work been done? | What the second try does |
| --- | --- | --- |
| before the work | no | does it |
| during the work | no, it was taken back | does it |
| after the work, before the answer has arrived | yes | gets the stored answer |

So with the key, trying again is right in every case. Without it, there is no right reaction, since the first and the last line ask for the opposite.

An operation is called *idempotent* if doing it twice has the same effect as doing it once. "Set the price to 5" is so by itself. "Add 5" is not, and the key makes it so.

### Why one transaction

Suppose that the work was committed first, and the key after it. If the server fails between the two, the payment exists and the key does not. The next try pays again. In the other order, the key exists without a payment, and it is never made up for. No order of two separate steps is right.

## Explanation

The key stands for the *intention* and not for the try. It is made when the user presses the button, and it has to be stored before the first try. If each try makes a new key, the server sees two different payments. And two equal payments on purpose, such as two coffees, have two keys.

The comparison of the requests catches errors in the program that sends them. A key that is used for another amount by mistake would otherwise get a friendly answer for a payment that was never made.

The key is the primary key of the table. That is the last safeguard. If two tries arrive at the same moment, both may find that the key is new. Then the second `INSERT` fails, its work is taken back, and it can fetch the answer of the first. In a real service, one catches this error and does exactly that.

What does not lie in the same database cannot be taken back this way. An e-mail stays sent. For such steps, one stores the intention first, and passes the key on to the other service, if it accepts one. Stripe does, in the header `Idempotency-Key`. Such keys are kept for a limited time, often a day.

## Afterwards

<details>
<summary>What does idempotent mean?</summary>

Doing it several times has the same effect as doing it once.

</details>

<details>
<summary>Who makes the idempotency key, and when?</summary>

The one who sends the request, once for each intention and before the first try. All further tries use the same key.

</details>

<details>
<summary>Why must the key be stored in the same transaction as the work?</summary>

Otherwise a failure between the two leaves work without a key, which is then done again, or a key without work, which is then never done.

</details>
