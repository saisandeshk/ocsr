---
name: syssec-information-flow
title: A secret must not leave by a detour (information flow)
tags: [security, access control, operating systems]
difficulty: Intermediate
---

## Statement

Ada may read the list of salaries, and she may write to the public notice board. Both are fine. One day she starts a program that sorts lists, and it copies the salaries to the board. Every single step was allowed, since the program runs with Ada's rights. Permissions that look at one step at a time cannot see what is wrong here. One has to follow the *information*.

So each file gets a label: a set of words that say what is in it, such as `{"salary"}`. The empty set is public. A *reference monitor* sees every step of every process and remembers what each process may have learned. This memory is called its *taint*. It begins empty, and grows.

Write a class `Monitor`.

- `Monitor(labels, clearance)` gets two dictionaries: the label of each file, and for each process the words that it is allowed to learn at all.
- `read(process, file)`: allowed if the label of the file is a subset of the clearance of the process. Then the label is added to its taint.
- `write(process, file)`: allowed if the taint of the process is a subset of the label of the file.
- `send(sender, receiver)`: a message from one process to another. Allowed if the taint of the sender is a subset of the clearance of the receiver. Then the taint of the sender is added to that of the receiver.

Each of the three returns `True` if the step is allowed, and `False` if not. A step that is refused does not happen, and changes nothing.

### Example

Follow the word `salary` from the list of salaries through two processes.

```python
labels = {
    "salaries": {"salary"},
    "report": {"salary", "plans"},
    "board": set(),
}
clearance = {"sorter": {"salary"}, "mailer": {"salary"}, "clock": set()}
monitor = Monitor(labels, clearance)
print(monitor.write("sorter", "board"))
print(monitor.read("sorter", "salaries"), monitor.write("sorter", "board"))
print(monitor.write("sorter", "report"), monitor.read("sorter", "report"))
print(monitor.send("sorter", "clock"), monitor.send("sorter", "mailer"))
print(monitor.write("mailer", "board"), monitor.write("clock", "board"))
```

```text output
True
True False
True False
False True
False True
```

The sorter may write to the board until it has read the salaries, and no longer after that. The mailer has never opened the list. After the message it may not write to the board either.

### Rules

- The labels of files never change, whatever is written to them.
- A process that is sent something or reads something keeps its taint for good.
- The dictionaries and sets that are passed in stay as they were, also when the monitor works on.
- All files and processes that are named are in the dictionaries.

### Hints

<details>
<summary>Hint 1: which way the arrow points</summary>

In all three steps, information flows from somewhere to somewhere. Write the two ends down for each: which set describes what flows, and which one says what the other end may hold?

</details>

<details>
<summary>Hint 2: sets in Python</summary>

`a <= b` asks whether `a` is a subset of `b`. `a |= b` puts all of `b` into the *same* set `a`, and `a = a | b` makes a new one. Which of the two is dangerous if `a` came from somebody else?

</details>

## Theory

### Why no detour is left

Claim: at any moment, whatever a file holds comes only from files whose labels are subsets of its own label (or from itself).

Follow one piece of information from the file $A$ to the file $B$, through any number of processes. The first process read $A$, so its taint contains the label of $A$. Each message passes the taint on, and a taint never shrinks. So the last process, the one that writes to $B$, has the label of $A$ in its taint. It may write only if its taint is a subset of the label of $B$. So the label of $A$ is a subset of the label of $B$. If the information rests in other files on its way, the same holds from file to file, since a subset of a subset is a subset.

The monitor never looked at what was written. It assumes the worst: that everything a process has learned is in everything it says.

### Reading down, writing up

With ranks in place of sets, such as public, secret and top secret, these are the two rules of Bell and LaPadula from 1973. No process reads what is above its clearance, and no process writes to a place below what it has learned. The second is the unfamiliar one. A general may not write an open letter, for the program that the general uses could put something in it.

## Explanation

The three methods are the same rule. Information flows along an arrow, and the set at its beginning must be a subset of the one at its end. In `write`, a common mistake is to turn the test around, or to ask for equality. The sorter may write to the report, which has more labels, and may not read it.

The other mistake is a set that is shared. If the taint of a process starts out as the label of the first file it has read, and grows with `|=`, then the file's label grows with it. The first public file that was read becomes secret for all.

The price shows after a day of work: everything has become tainted, and nothing can be written to the board anymore. This is called *label creep*. Real systems therefore have a door in the wall, a small program that is trusted to remove a label, for example after it has replaced the salaries by their mean. All the care then goes into this program.

And the monitor sees only the steps that it knows. A process can also speak by being slow or fast, or by filling the disk or not. Such *covert channels* cannot be closed completely, only made narrow.

The same idea works inside one program. Perl can mark what comes from outside as tainted and refuses to use it in a command, until somebody has checked it. There, the label means "not to be trusted" and not "secret", and the arrows are turned around.

## Afterwards

<details>
<summary>Why do permissions on files not stop a program that copies a secret to a public place?</summary>

They look at each step by itself. Reading the secret is allowed, and writing to the public place is allowed. Nobody remembers that the one came before the other.

</details>

<details>
<summary>When may a process write to a file, if labels are sets?</summary>

If everything that it may have learned is allowed in the file: its taint has to be a subset of the file's label.

</details>

<details>
<summary>What is label creep?</summary>

Taints only grow. After some time, processes carry so many labels that they can hardly write anywhere. So a trusted program is needed that may remove a label.

</details>
