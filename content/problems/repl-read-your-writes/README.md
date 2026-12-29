---
name: repl-read-your-writes
title: You save, look again, and it is gone (read your own writes)
tags: [distributed-systems, replication, databases]
difficulty: Beginner
---

## Statement

You change the text of your profile and press "Save". The page loads again and shows the old text. You save it a second time. Nothing was lost: the change went to the *leader* of the database, and the page was read from a *follower*, a copy that is a little behind. A second later everything is right. But nobody trusts a program that forgets what one has told it.

One could read everything from the leader, and then the followers would be of no use. A better way is to remember how far the copy has to be. All changes of the leader have numbers, 1, 2, 3 and so on. The *position* of a copy is the number of the last change that it has. So one keeps a single number for each user, the *token*.

`leader` and the followers are given. `copy.position` is the position, and `copy.read(key)` returns the value there, or `None`. `leader.write(key, value)` makes a change and returns its number.

Write a class `Session(leader, followers, token=0)`, one for each user. The attribute `token` is the position that a copy needs at least so that this user may read from it.

- `write(key, value)` writes through the leader. From then on, the user must see this change.
- `read(key)` returns the value from a follower that is far enough. If there is none, it reads from the leader. And time must not run backward for this user: once they have read from a copy, they must not get to one that is further behind.

### Example

```python
leader = Leader()
near, far = Follower(leader), Follower(leader)
ann, bob = Session(leader, [near, far]), Session(leader, [near, far])
leader.write("ann", "old text")
near.catch_up()
far.catch_up()

ann.write("ann", "new text")
print(ann.read("ann"), "|", bob.read("ann"))
far.catch_up()
print([bob.read("ann") for _ in range(4)], ann.token, bob.token)
```

```text output
new text | old text
['new text', 'new text', 'new text', 'new text'] 2 2
```

Bob may see the old text for a while. Once he has seen the new one, the old one does not come back.

### Rules

- Followers are taken in turns. A read begins its search with the follower behind the one that was used last, and at the first read with the first follower. After the last one comes the first one again. If the leader is used, the turn stays where it is.
- After a read from a copy, the token is at least the position that this copy had at that moment. This also holds for the leader.
- The token never becomes smaller. It is an ordinary number that can be stored, and a new `Session` with it goes on where the other one has stopped, for example on another device.
- A follower that is exactly at the token is far enough.

### Hints

<details>
<summary>Hint 1: what changes the token?</summary>

A write returns a number, and a read has the position of its copy. In both cases, the token becomes the larger of two numbers.

</details>

## Explanation

There are two promises here, and people often keep only the first one. *Read your writes*: what I have written, I see. *Monotonic reads*: what I have seen once does not disappear again. The second one concerns everybody who only reads. Without it, a comment is there, is gone after the next click, and comes back, depending on which copy has answered.

Both are promises to *one user*. Nothing is said about what two people see at the same moment. That is why they are cheap: no copy has to ask another one, and a number in a cookie is enough.

A popular shortcut is a rule such as "for one minute after a write, read from the leader". It needs no numbers and no support from the database. It fails on the day on which a follower is two minutes behind. Another one is to send each user always to the same follower. This gives monotonic reads as long as this follower lives, and does nothing for the first promise.

The larger the token, the fewer followers are far enough. If a user reads from the quickest copy, all others are out of the question for a while. So one read from the leader brings the next ones to the leader too. A gentler way is to set the token only as far as is needed for the *data that was read*, and for this each value has to carry the number of its change.

Databases have what is needed. In PostgreSQL, the position is the place in the write-ahead log, and MySQL can wait on a follower until a certain change has arrived.

## Afterwards

<details>
<summary>What do "read your writes" and "monotonic reads" promise?</summary>

The first: a user sees their own changes at once. The second: once they have seen a certain state, they never see an older one.

</details>

<details>
<summary>How can both be kept with a single number for each user?</summary>

It is the position in the sequence of changes that the user has written or seen. They may only read from copies that are at least that far.

</details>

<details>
<summary>Why not read everything from the leader?</summary>

Then the followers take no load away, and users far from the leader wait for each read.

</details>
