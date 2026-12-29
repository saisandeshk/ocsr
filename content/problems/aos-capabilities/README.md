---
name: aos-capabilities
title: A key that can be lent, and taken back (capabilities)
tags: [operating systems, security, isolation]
difficulty: Advanced
---

## Statement

In most systems, a program may do whatever its user may do. A little plugin for your editor can read all of your files, because you can. In a kernel like seL4, a program can touch only what somebody has handed to it.

What is handed over is a *capability*: the right to do certain things with one certain object. The kernel keeps it. The program only holds a number, like the number of an open file, and the number means nothing in any other program. A capability can be copied to another process, with the same rights or fewer. And whoever gave it can take back all copies, and the copies of those copies, with one call.

Write a class `Kernel`. Processes are names, and rights are letters: `"r"` to read, `"w"` to write, `"g"` to grant, which means to pass on. A set of rights is written as a text such as `"rg"`.

- `create(process, thing, rights)` makes a first capability for a thing, and gives it to a process. It returns the number of the capability in this process.
- `use(process, number, right)` returns the thing, if the capability has this right.
- `grant(process, number, to, rights)` gives the process `to` a copy with these rights, and returns its number there. The capability needs the right `"g"`, and the copy can have only rights that the original has.
- `revoke(process, number)` removes everything that was copied from this capability, over any number of steps and in all processes. The capability itself stays.
- `delete(process, number)` removes only this capability. Its copies stay. From then on they count as copies of the one that it was copied from.

Whatever is not allowed raises `Denied`, which is given.

### Example

The shell lends a file to the editor, and the editor passes it on to a plugin, for reading only.

```python
kernel = Kernel()
kernel.create("shell", "diary.txt", "rwg")
kernel.create("shell", "taxes.txt", "rwg")
kernel.grant("shell", 0, "editor", "rwg")
kernel.grant("editor", 0, "plugin", "r")


def ask(process, number, right):
    try:
        return kernel.use(process, number, right)
    except Denied as no:
        return f"denied: {type(no).__name__}"


print(ask("plugin", 0, "r"), "|", ask("plugin", 0, "w"), "|", ask("plugin", 1, "r"))
kernel.revoke("shell", 0)
print(ask("plugin", 0, "r"), "|", ask("editor", 0, "r"), "|", ask("shell", 0, "w"))
```

```text output
diary.txt | denied: Denied | denied: Denied
denied: Denied | denied: Denied | diary.txt
```

The plugin cannot even name the second file. And the shell takes back what the plugin has, though it has never heard of a plugin.

### Rules

- The numbers of a process count up from 0, over `create` and `grant` together. A number is never given out again, also not after its capability is gone.
- A number that a process does not have, or no longer has, raises `Denied` in every method.
- A call that raises `Denied` changes nothing and uses up no number.
- `grant` may give a copy to the same process.
- Two calls of `create` for the same thing make two capabilities that have nothing to do with each other.
- Copies of copies may form a chain of some thousands. Python stops a function that calls itself more than about 1,000 times.

### Hints

<details>
<summary>Hint 1: what does the kernel have to know?</summary>

For each capability: the thing, the rights, and which capability it was copied from. The pair of process and number is a good name for a capability.

</details>

<details>
<summary>Hint 2: everything below one of them</summary>

A copy is always younger than its original. If you go through all capabilities from the oldest to the youngest, you have decided about each original before you come to its copies. What do you have to remember on the way?

</details>

<details>
<summary>Hint 3: one goes, and its copies stay</summary>

If the original of a copy is deleted, the copy needs a new parent, so that somebody can still take it back. Is the new parent older than the copy as well?

</details>

## Theory

### Naming is permission

A program that opens a file by its path does two things: it says which file it means, and hopes that it may. The two can come apart. The classic story: a compiler runs with the right to write into the file with the bills. A user tells it to write its output "to the file with the bills". The compiler may, so it does, and the bills are gone. It was tricked into using a right of its own for the wish of somebody else. This is called the *confused deputy*.

With capabilities, the user has to hand over the output file, and can only hand over what they have. There is no way to name a thing without having the right to it.

### Rights can only shrink

Let $R(c)$ be the rights of the capability $c$. Each copy has $R(\text{copy}) \subseteq R(\text{original})$, so along every chain

$$R(c_n) \subseteq \dots \subseteq R(c_1) \subseteq R(c_0)$$

However a process passes its capabilities around, nobody ends up with more than was there at the start. To know what a program can do at most, one looks at what it holds and at whom it can talk to. That is why the isolation of a kernel like seL4 can be proved, and not only tested.

## Explanation

`held` is a dictionary, and a Python dictionary keeps the order in which things were put in. A copy always comes after its original. So one pass is enough for `revoke`: when a copy is reached, it is already known whether its original goes.

`delete` gives the copies to the grandparent, which is older still, and the order holds. If one forgot this, a process could make a copy, delete the original, and nobody above could ever take the copy back.

seL4 works in the same way. Its capabilities lie in a list in which the copies follow their original, so `revoke` goes along this list until the family ends. What you called `create` is stricter there: a kernel object is made from a capability for free memory, so even memory is handed out like this, and taking back the capability for the memory ends everything that was made of it.

A file descriptor in Unix is half a capability. It is a number that means nothing in another process, it can be sent to one through a socket, and it carries its own rights. But it cannot be taken back, and the program can still open other files by their names. FreeBSD's Capsicum and WebAssembly's WASI close that second door.

## Afterwards

<details>
<summary>What is a capability?</summary>

The right to do certain things with one certain object, kept by the kernel. A process holds only a number for it. It can use the thing if it has been given such a number, and has no other way to name it.

</details>

<details>
<summary>What is a confused deputy?</summary>

A program with rights of its own that somebody else tricks into using them, by naming a thing that they may not touch themselves. With capabilities, one has to hand over the thing, and can hand over only what one has.

</details>

<details>
<summary>How can the owner of a file take it back from a program that it has never heard of?</summary>

The kernel remembers for each capability which one it was copied from. Taking back removes the whole tree below a capability, through all processes.

</details>
