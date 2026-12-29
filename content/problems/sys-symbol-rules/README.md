---
name: sys-symbol-rules
title: Two files define the same name (strong, common and weak symbols)
tags: [linking, symbols, C]
difficulty: Intermediate
---

## Statement

Each C file is compiled alone. Whether two files mean the same thing by `count` comes up only when the linker puts them together. It sees names, letters and sizes, and no types. Sometimes it stops with an error, and sometimes it picks one of the definitions and says nothing.

A file is a pair `(file, symbols)`, and each symbol is `(name, letter, size)`, with the letters that `nm` prints:

| letter | what it is | rank |
| --- | --- | --- |
| `T` `D` `B` | a function, a variable with a value, a variable without one: *strong* | 3 |
| `C` | *common*: `int x;` compiled with `-fcommon`, the default before gcc 10 | 2 |
| `W` `V` | a *weak* function and a weak variable, `__attribute__((weak))` | 1 |
| `U` | used here and defined somewhere else | |
| `w` | used here, and may be missing | |
| `t` `d` `b` | private to this file, declared with `static` | |

Write two functions.

- `resolve(files)` returns `(owner, errors)`. `owner` maps each defined name to `(file, size)` of the definition that wins. `errors` is a list of strings.
- `overruns(files)` finds what the linker does not tell: files that were compiled for a variable larger than the one they get.

### Example

`log.c` says `long level;`, and `main.c` says `int level = 3;`. The program links without an error, and each time `log.c` writes its 8 bytes, 4 of them hit another variable.

```python
files = [
    ("main.o", [("main", "T", 40), ("level", "D", 4), ("report", "U", 0)]),
    ("log.o", [("report", "T", 90), ("level", "C", 8), ("hook", "W", 1)]),
    ("extra.o", [("hook", "T", 25), ("flush", "U", 0)]),
]
owner, errors = resolve(files)
for name in owner:
    print(name, owner[name])
print(errors)
print(overruns(files))
```

```text output
main ('main.o', 40)
level ('main.o', 4)
report ('log.o', 90)
hook ('extra.o', 25)
['extra.o: undefined reference to flush']
[('log.o', 'level', 8, 4)]
```

### Rules

- The highest rank wins, whatever the order of the files. Among equal weak definitions the first one wins. Among common ones the largest wins, and the first of the largest.
- Two strong definitions are an error, `"b.o: multiple definition of x, first in a.o"`, where `a.o` is the first strong one and stays the owner. Each further one gives an error of its own.
- A `U` whose name has no owner is an error, `"main.o: undefined reference to flush"`. A `w` is never one.
- All errors of the first kind come first, then all of the second kind, each in the order of the files and of the symbols inside.
- Private symbols take no part. They define nothing for others, and they do not clash.
- `owner` has its names in any order. A file has at most one symbol for each name.
- `overruns(files)` returns a list of `(file, name, own size, real size)` in the order of the files and symbols. It looks at `C` and `V` alone, because the size of a function is the length of its code, and nobody writes into it.

### Hints

<details>
<summary>Hint 1: one number for each letter</summary>

If you keep the rank of the current owner beside it, then all the rules for two definitions are one comparison. What has to happen if the new rank is higher, lower or equal?

</details>

<details>
<summary>Hint 2: when is a name undefined?</summary>

A file may use a name that only a later file defines. So how many times do you have to walk through the files?

</details>

## Explanation

The danger is in the ranks. Two strong definitions stop the link, and that is good. A strong and a common one do not, and the linker does not compare the sizes in a way that stops you. The 8-byte write in `log.o` was fixed when `log.c` was compiled, and nobody goes back to it. Since gcc 10 the default is `-fno-common`: then `long level;` has the letter `B`, both are strong, and the same mistake gives an error.

The repair is in the source: one file defines the variable, a header declares it with `extern`, and both files include the header. Then the compiler sees both types at once and complains.

`owner` says more than which value wins. The other definitions are not used by anybody, not even by the file that has them: a call of `hook` inside `log.o` goes to the one in `extra.o`. Libraries use that on purpose. They define a weak function as a default, and a program replaces it by defining its own.

Real linkers know more kinds. C++ marks inline functions and templates as weak, since each file that uses them has a copy. That is the reason why the same class with two different definitions in two files links without a word and then behaves in strange ways.

## Afterwards

<details>
<summary>What happens with two strong definitions, and what with a strong and a weak one?</summary>

Two strong ones are an error of the linker. With a strong and a weak one, the strong one is used by everybody, and there is no message.

</details>

<details>
<summary>Why can a write to a global variable change another variable, although all indices are right?</summary>

Two files define the same name with different types, and the linker took the smaller one. The code that was compiled for the larger one writes past its end.

</details>

<details>
<summary>How do you share a global variable between C files?</summary>

Define it in one file, and declare it with `extern` in a header that all of them include, the defining file too.

</details>
