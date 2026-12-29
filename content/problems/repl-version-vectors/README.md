---
name: repl-version-vectors
title: Two carts, and both of them are right (version vectors)
tags: [distributed-systems, replication]
difficulty: Advanced
---

## Statement

You put a book into your cart on the phone. At the same time, your friend puts a game into the same cart on the laptop. The two devices talk to two copies of the shop's database that cannot reach each other at the moment. Later the copies compare notes. If the newer write wins, the book or the game is gone, and nobody ever hears of it. The clock cannot tell that something is wrong here. What one has to know is whether the one who wrote *had seen* the other write.

So everything that is read comes with a *context*, which says what has been seen, and whoever writes gives the context back. With it, a copy can tell two cases apart. If the writer had seen the old value, the new one takes its place. If not, both are kept, as *siblings*, until somebody has seen them both and decides.

A context is a dictionary from the name of a copy to a number. Each copy counts the writes that it takes: 1, 2, 3 and so on. The context `{"A": 3, "B": 1}` says: all writes up to the third one of A have been seen, and the first one of B.

Write a class `Copy(name)` for the value of a single key.

- `get()` returns a pair: the list of all values that are valid at the moment, and the context.
- `put(value, context)` takes a write of somebody who has seen `context`. All values that they had seen are replaced. All others stay beside the new one.
- `merge(other)` takes over everything that another copy knows. The other one stays as it is. A value that one of the two has, and that the other one *has seen and does not have any more*, was replaced and disappears.

### Example

The two devices write without knowing of each other. Then somebody sees both carts and puts them together.

```python
a, b = Copy("A"), Copy("B")
a.put({"tea"}, {})
b.merge(a)
_, phone = a.get()
_, laptop = b.get()
a.put({"tea", "book"}, phone)
b.put({"tea", "game"}, laptop)
a.merge(b)
values, seen = a.get()
print([sorted(v) for v in values], seen)

a.put(set.union(*values), seen)
b.merge(a)
values, seen = b.get()
print([sorted(v) for v in values], seen)
```

```text output
[['book', 'tea'], ['game', 'tea']] {'A': 2, 'B': 1}
[['book', 'game', 'tea']] {'A': 3, 'B': 1}
```

The tea alone was seen by both and is gone. The two carts stand side by side, until a third write replaces both.

### Rules

- The empty context `{}` means that nothing has been seen.
- The values are in the order of their writes: first by the name of the copy that took the write, then by its number there.
- Two writes with the same context at the *same* copy did not know of each other either. Both stay.
- `put` can get a context that contains writes this copy has not heard of yet. If they arrive later, they count as replaced.
- A context comes from a `get` of some copy, unchanged. To change what `get` has returned must not change the copy, apart from the values themselves.
- Values may be equal, and they need not be hashable. Two writes of equal values are two values.

### Hints

<details>
<summary>Hint 1: each value needs a birth certificate</summary>

Store with each value which copy took the write and as which number. Then the question "has this context seen this value?" is a comparison of two numbers.

</details>

<details>
<summary>Hint 2: what does a copy have to remember?</summary>

The values that are valid, each with its certificate, and what the copy has *seen*, a context of its own. A write that it has seen and that is not among its values is one that has been replaced.

</details>

<details>
<summary>Hint 3: three groups when two copies meet</summary>

Values that both have, that only one has, and that only the other has. The first group stays. For the other two, ask the context of the one that does not have it.

</details>

## Theory

### When does one write replace another?

Let a write be the event $(c, k)$, number $k$ at the copy $c$. A context $V$ has seen it if $V[c] \ge k$. One number for each copy is enough, because nobody can have seen the third write of a copy without the first two.

If a write has the context $V$, it replaces exactly the events that $V$ has seen. For two writes there are then three possibilities: the first was seen by the second, the second by the first, or neither. The last case is called *concurrent*. It does not mean "at the same time". It means that neither could have known of the other.

Clocks put all events into one row. They always say which was first, and never that the question makes no sense.

## Explanation

Many descriptions store one vector with each value and compare vectors. This has a well-known error. Two people write through the same copy, both with the empty context. The vectors become `{A: 1}` and `{A: 2}`. The second looks as if it had seen the first, and a write is lost. The certificate of the value has to be kept apart from what its writer had seen. In articles, it is called a *dot*, and the whole a *dotted* version vector. The store Riak changed to it after it had collected thousands of false siblings in some places.

What to do with siblings is a question to the application. For a cart, one can unite the sets, and then a thing that was removed comes back now and then. This happened to Amazon, who described the method in 2007. There are data types that carry the rule for uniting within them, called CRDTs. A set in which each entry has its own dot is the next step from what you have written here.

Many databases take the other way and let the newest clock win. This is not wrong for a value that is measured again every second. For something that people have typed, it is silent loss.

If you use Git, you know all this: two commits with the same parent are siblings, a merge has seen both, and the program asks you if it cannot decide.

## Afterwards

<details>
<summary>When are two writes called concurrent?</summary>

If neither of the two writers had seen the write of the other. The time on the clock does not matter.

</details>

<details>
<summary>What does the context do that a reader gets and a writer gives back?</summary>

It says which writes were seen. The new value replaces exactly these, and all others stay beside it.

</details>

<details>
<summary>What is wrong with "the newest clock wins"?</summary>

If two people write without knowing of each other, one of the two writes disappears, and nobody is told.

</details>
