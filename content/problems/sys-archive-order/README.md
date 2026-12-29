---
name: sys-archive-order
title: Why the library stands too early on the line (static archives)
tags: [linking, libraries, search]
difficulty: Intermediate
---

## Statement

`gcc main.o libwords.a` works. `gcc libwords.a main.o` says `undefined reference`, although both lines name the same files. The linker reads the line once, from left to right, and a library is asked only for what is missing at that moment.

An object file is a triple `(name, defines, needs)` with two sets of names. A static library, an *archive*, is a list of object files, its members. `files` maps each file name to a list of such triples: many for an archive, whose name ends in `.a`, and one for an object file.

Write two functions.

- `link(files, line)` goes through the names in `line` as the linker does, and returns `(taken, missing)`: the names of all object files that are in the program, in the order in which they got in, and the names that are still undefined at the end, as a sorted list.
- `shortest(files, objects, archives)` finds the shortest list of archives to put behind the `objects`, such that nothing is missing. An archive may stand there several times. If no list works, it returns `None`.

What the linker does with an object file: it takes it. What it does with an archive: it goes through the members in their order and takes each one that defines a name which is undefined at that moment. If it took any, it goes through them again, until a whole pass takes nothing. Then it goes on, and it does not come back.

### Example

Each of the two libraries needs the other one. One pass over each is not enough, in no order.

```python
files = {
    "main.o": [("main.o", {"main"}, {"parse"})],
    "libtext.a": [
        ("split.o", {"split"}, set()),
        ("parse.o", {"parse"}, {"push"}),
        ("fail.o", {"fail"}, {"print_line"}),
    ],
    "liblist.a": [
        ("list.o", {"push", "pop"}, {"fail"}),
        ("print.o", {"print_line"}, set()),
    ],
}
print(link(files, ["libtext.a", "main.o"]))
print(link(files, ["main.o", "libtext.a", "liblist.a"]))
print(shortest(files, ["main.o"], ["liblist.a", "libtext.a"]))
```

```text output
(['main.o'], ['parse'])
(['main.o', 'parse.o', 'list.o'], ['fail'])
['libtext.a', 'liblist.a', 'libtext.a', 'liblist.a']
```

### Rules

- A name is undefined if a file that was taken needs it and no file that was taken defines it. A file may need a name that it defines itself.
- The names of the object files are all different, also between archives. A member that is in the program is not taken again.
- An object file in `line` is always taken, whether anybody needs it or not. It stands there once.
- You need not look for names that are defined twice.
- If several lists have the smallest length, return the first one in the order of `archives`: compare the first entry, then the second, and so on. If nothing is missing without any archive, the answer is `[]`.
- There can be eight archives and a list of ten or more entries, so not all lists can be tried.

### Hints

<details>
<summary>Hint 1: what has to be remembered while reading the line</summary>

Two sets are enough: all names that are defined so far, and all names that are needed so far. What is undefined follows from them.

</details>

<details>
<summary>Hint 2: when are two lists as good as each other?</summary>

If two lists of archives have pulled in the same object files, then whatever comes behind them has the same effect. So of all lists that lead to the same set of files you need to keep only one.

</details>

<details>
<summary>Hint 3: the shape of the search</summary>

It is a breadth-first search. A node is the set of files that were taken, and there is an edge for each archive. In which order do you have to try the archives, so that the first answer is also the right one of several?

</details>

## Explanation

The member is the unit, not the function. Whoever needs `push` gets all of `list.o`, with `pop` and with everything that `list.o` needs. That is why the C library has one small file for almost each function, and why a program that prints one line can still contain hundreds of files: each one brings needs of its own.

The order in a line follows from the rule: a file has to stand before the library that defines what it uses. So objects come first, and the most basic library last. If two libraries need each other, one of them is named twice, or the pair is put between `--start-group` and `--end-group`, and then the linker goes around until nothing changes.

In `shortest`, a new state is always a larger set of files, or the same one. So there are no circles, and an archive that adds nothing is never part of a shortest list. Without the set of known states, eight archives and twelve places would give $8^{12}$, about 69 billion lists.

Other linkers do it differently. LLVM's `lld` and `mold` remember all members of all archives that they have seen, and take one later if it is needed. With them `gcc libwords.a main.o` works, and the mistake appears when somebody else builds the program with another linker.

## Afterwards

<details>
<summary>Why does `gcc libwords.a main.o` fail with GNU ld?</summary>

When the linker reads the archive, nothing is undefined yet, so it takes no member. When `main.o` then needs a function, the archive is not looked at again.

</details>

<details>
<summary>How much of a static library ends up in the program?</summary>

The members that define a name which was undefined when the archive was read, each one as a whole, and what those members need in turn.

</details>

<details>
<summary>What do you do when two archives need each other?</summary>

Name one of them a second time behind the other, or put both into a group that the linker reads until nothing new is taken.

</details>
