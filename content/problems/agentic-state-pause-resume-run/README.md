---
name: agentic-state-pause-resume-run
title: The program dies, and the agent goes on (durable execution)
tags: [agents, reliability]
difficulty: Advanced
---

## Statement

An agent has been at work for an hour. It has read pages, asked a model forty times, and sent an email. Then the machine is restarted. Starting over costs the forty questions again, and sends the email twice. Saving the state sounds right, but the state of a running program is spread over its variables, and nobody writes them all down.

There is a way that needs no change to the program: a *journal*. Whenever a step is done, its result is written down. After a crash, the program starts from its first line again. Each step looks into the journal first. If its result is there, the step is not done but only looked up, and the program runs in a moment to where it was. From there on, it goes on for real.

Write the class `Journal`.

- `Journal(entries)` takes a list, in which it finds what earlier starts have written, and to which it adds. The list is what survives a crash, as a file would.
- `step(name, do)` returns the result of a step. If the journal has an entry for this step, that is the result, and `do` is not called. Otherwise it calls `do()`, adds the pair `(name, result)` to `entries`, and returns the result.

The steps are known by their order: the first call of `step` after a start belongs to the first entry, the second to the second. The name is there to notice trouble. If the entry at this place has another name, the program has changed since, and the journal no longer fits: raise a `ValueError`.

### Example

An agent with three steps, of which the second fails at the first start. At the second start, the search is not done again.

```python
def agent(journal, network):
    pages = journal.step("search", lambda: print("searching") or 3)
    text = journal.step("ask", lambda: network(pages))
    return journal.step("mail", lambda: print("mailing") or f"sent: {text}")

def broken(pages):
    raise ConnectionError("no network")

entries = []
try:
    agent(Journal(entries), broken)
except ConnectionError as e:
    print("crash:", e, entries)
print(agent(Journal(entries), lambda pages: f"{pages} pages read"))
print(agent(Journal(entries), broken))
```

```text output
searching
crash: no network [('search', 3)]
mailing
sent: 3 pages read
sent: 3 pages read
```

### Rules

- If `do` raises an error, nothing is written down, and the error goes on to the caller.
- A step may have the same name as another one. Its place counts.
- The result can be anything, `None` too.
- If the names do not fit, `do` is not called and `entries` stays as it is.

### Hints

<details>
<summary>Hint 1: where am I?</summary>

A counter that begins at 0 with each new `Journal` and goes up by one with each step says which entry belongs to this step.

</details>

<details>
<summary>Hint 2: None is a result</summary>

Do not ask whether the entry is something, but whether there is one: is the counter smaller than the number of entries?

</details>

## Theory

### What the program has to promise

Looking up works only if the program takes the same way at every start. It must not depend on anything that is not in the journal: the time of day, a random number, the order in which a set gives its elements. All of that has to go through `step` as well. Then the first start writes the number down, and every later one gets the same. A program with this property is called *deterministic*.

### The gap that remains

The email is sent, and the machine dies before the entry is written. At the next start, it is sent again. No journal can close this gap from its side, whichever of the two comes first. The other side has to help: every order carries a key, and [the same key twice is done only once](agentic-state-idempotent-execution).

## Explanation

The class is short because the program does the hard part by itself: it runs again from the top, and its variables get the same values as before. Nothing has to know what a "state" is.

Temporal, Restate and the "durable functions" of the large clouds work like this, and so do agent frameworks that let a run wait for days until a person agrees. To wait is only another step, whose result comes later.

The check of the names finds the most frequent mistake: the program was changed while old runs were still under way, and a new step was put in the middle. All later steps would then get the results of others. So real systems keep the old version of the program until its last run is over.

Databases have the same idea at their heart: [first write down what is done, then do it](data-storage-transactions).

## Afterwards

<details>
<summary>How can a program go on after a crash without saving its variables?</summary>

It starts from its first line again, and each step that was done takes its result from a journal. Its variables get the same values as before.

</details>

<details>
<summary>Why must such a program not ask for the time or a random number directly?</summary>

It would take another way at the next start, and the entries of the journal would no longer fit. These have to be steps too.

</details>
