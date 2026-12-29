---
name: sys-lazy-binding
title: Whose malloc is it? (GOT, PLT and the search order)
tags: [linking, shared libraries, interposition]
difficulty: Intermediate
---

## Statement

A program that uses shared libraries is not complete when it starts. The dynamic linker has to find each function that it calls, in one of dozens of libraries. That costs time, so the search is put off until the first call. And whoever comes first in the search order can put himself between a program and its libraries: a tool that counts each `malloc` works like that, without a change to the program.

A module, the program or a library, is `Module(defines, uses, needs)`: the names of the functions that it defines, the names that it calls through the dynamic linker, and the names of the libraries that it was linked with. `modules` maps the name of each file to its `Module`.

Write `search_order(modules, program, preload=())`. It returns a list of file names: the program first, then the libraries in `preload`, then the `needs` of all of these, and then the needs of those, level by level.

Then write the class `Binder(modules, program, preload=(), now=False)`:

- `call(module, name)`: the code in `module` calls the function `name`. It returns the file whose function runs, the first in the search order that defines it. Each module has a table of its own with one slot for each name, the *global offset table* (GOT). An empty slot is filled by a search. A filled one is used as it is.
- `after(module, name)`: the first file *behind* `module` in the search order that defines `name`. With this a wrapper finds the function that it wraps.
- `searched`: how many files the binder has looked into so far, by `call`, `after` and `now` together.

With `now=True` the slots for all `uses` of all modules in the search order are filled at the start.

### Example

`trace.so` is loaded in front and defines a `malloc` of its own. It gets the calls of the program and those of `libtext.so` too.

```python
modules = {
    "count": Module({"main"}, {"split", "malloc"}, ["libtext.so", "libc.so"]),
    "libtext.so": Module({"split", "trim"}, {"malloc", "trim"}, ["libc.so"]),
    "libc.so": Module({"malloc", "printf"}, set(), []),
    "trace.so": Module({"malloc"}, {"printf"}, ["libc.so"]),
}
binder = Binder(modules, "count", preload=["trace.so"])
print(search_order(modules, "count", ["trace.so"]))
print({binder.call("libtext.so", "malloc") for _ in range(1000)}, binder.searched)
print(binder.after("trace.so", "malloc"), binder.searched)
print(Binder(modules, "count", preload=["trace.so"], now=True).searched)
```

```text output
['count', 'trace.so', 'libtext.so', 'libc.so']
{'trace.so'} 2
libc.so 4
14
```

### Rules

- Each file stands in the search order once, at the first place where it comes up. Libraries can need each other in a circle.
- A search looks into the files one after the other and stops at the first one that defines the name. Each file that it looks into counts, the last one too. If no file defines the name, all of them have been looked into, and a `LookupError` is raised.
- `after` does not use the slots: it searches each time, from the file behind `module` on.
- A module's calls go through the search even if it defines the function itself.
- With `now=True` a name that nobody defines raises the `LookupError` in the constructor. Without it, the error comes with the first call, and again with each further one.
- `call` can also get a name that is not in the `uses` of the module. It is treated like the others.

### Hints

<details>
<summary>Hint 1: level by level</summary>

The search order is a breadth-first walk over the libraries, with a queue that starts with the program and the preloaded ones. In Python a list can grow while a `for` loop goes over it.

</details>

<details>
<summary>Hint 2: one search for three purposes</summary>

`call`, `after` and `now` differ in the place where the search begins and in what happens with the result. Which key does a slot need, if each module has its own table?

</details>

## Theory

### Two tables for one call

The code of a library is shared by all processes that use it, each with other addresses, so no address of a function may be written into the code. The address goes into a table among the data, the GOT, of which each process has its own copy. The code calls a small stub in the *procedure linkage table* (PLT), and this one jumps to the address in the slot.

At the start, the slot does not hold the function. It holds the address of a piece of code that calls the dynamic linker with the number of the slot. This one searches, writes the address into the slot and jumps there. The second call reads the slot and lands in the function directly. The stub has no `if`: it jumps through the slot in both cases, and only the content of the slot changes.

## Explanation

The number of searches depends on how many different functions are called, not on how often. A thousand calls of `malloc` cost one search.

With `now=True` all searches happen before `main`, also those for functions that are never called. Many distributions build programs like this today. It costs some time at the start, and in return the table can be made read-only afterwards. A writable table of function addresses is what an attacker looks for: whoever changes one slot decides what the next `printf` does. [What a file says about its defenses](bin-elf-protections) shows how to see that.

A mistake that people make is to give the program and the libraries one table together. The result of `call` is mostly the same, and the count is not. The real reason for separate tables is that code finds its slot by a fixed distance from itself, and that works only inside one file.

That a library searches for its own functions surprises many. In the example `libtext.so` calls its `trim` through the table, so that a program can replace it. It has a cost, and it can hurt: a program with a function `trim` of its own changes the library without knowing. So libraries hide all names that are not meant for others, with `static` or with `-fvisibility=hidden`.

A real search does not go through all names of a file. Each library has a hash table and a small filter in front of it that answers "not here" for most names. But a wrong file still costs a look, and with a hundred libraries that adds up.

## Afterwards

<details>
<summary>What does the slot of a function hold before the first call, and what after it?</summary>

Before it, the address of code that calls the dynamic linker. After it, the address of the function.

</details>

<details>
<summary>How can a tool see each malloc of a program that it did not compile?</summary>

It loads a library in front of all others, with `LD_PRELOAD`, that defines `malloc`. The search finds this one first. It counts, and calls the next `malloc` behind itself, which it finds with `dlsym(RTLD_NEXT, "malloc")`.

</details>

<details>
<summary>What does one gain and lose by binding all functions at the start?</summary>

The start takes longer, since functions are looked up that may never be called. Missing functions show up at once, and the table can be made read-only before the program runs.

</details>
