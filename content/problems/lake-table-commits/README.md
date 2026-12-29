---
name: lake-table-commits
title: A table made of files, and two who change it at once (a transaction log in a lake)
tags: [databases, analytics, concurrency]
difficulty: Advanced
---

## Statement

Large companies keep their data as files in a cheap store for objects. Such a store can do little: write a whole file under a name, and read it again. If a job replaces 500 small files with 5 large ones, a report that runs meanwhile counts some sales twice and others not at all. *Delta Lake* and *Iceberg* make a proper table of this, with one more kind of file. A table is what its *log* says. The log has numbered entries, and each one names the files that come in and those that go out.

The store has one helpful property. `store.put_new(name, content)` writes only if there is nothing under this name yet. It returns `True` if it has written, and `False` otherwise. If two do it at the same moment, one of them gets `False`. `store.get(name)` returns the content, or `None`.

Entry number $v$ of the log is stored under the *integer* $v$ as its name, beginning with 0. Its content is a pair `(added, removed)` of two frozensets of file names. The state after entry $v$ is the *version* $v$ of the table. Before entry 0, the version is $-1$ and the table is empty.

Write a class `Table(store)` that remembers nothing but the store.

- `version()` returns the number of the newest version.
- `files(version=None)` returns the set of the files that make up this version. Without a number, it is the newest one.
- `commit(base, added, removed=())` adds an entry. The change was prepared on the basis of version `base`. If others have been faster, it goes behind theirs, *as long as none of them has removed a file that this change removes as well*. In that case it raises `Conflict`, and nothing is written. It returns the number of the new version.

### Example

Two add files at the same time, and a third one has put `a` and `b` together into one file `ab`. A fourth one wanted to delete rows from `b` and has written `b2` for it, on the basis of version 1.

```python
table = Table(Store())
print(table.commit(-1, ["a"]), table.commit(-1, ["b"]))
print(table.commit(1, ["ab"], ["a", "b"]), table.commit(1, ["c"]))
try:
    table.commit(1, ["b2"], ["b"])
except Conflict as error:
    print("conflict:", error)
print([sorted(table.files(v)) for v in range(-1, 4)])
```

```text output
0 1
2 3
conflict: b
[[], ['a'], ['a', 'b'], ['ab'], ['ab', 'c']]
```

The fourth change is refused. If it had gone through, the rows of `b` would be in the table twice, in `ab` and in `b2`. Old versions can still be read.

### Rules

- The only writing is `put_new` with the next number. Another process can write between any two of your calls.
- Entries are never changed, and there are no gaps in the log.
- An entry that adds files without removing any can never be in conflict.
- `base` is a version that exists, or $-1$. All files in `removed` belong to that version.
- The message of `Conflict` is the name of the first file in conflict in alphabetical order. It is about the *earliest* entry with a conflict.
- `added` and `removed` can be any collections. What is stored is a pair of frozensets.

### Hints

<details>
<summary>Hint 1: from the base onward</summary>

Go through the numbers after `base`, one by one. If there is an entry, look for a conflict with it and go on. What does it mean if there is none?

</details>

<details>
<summary>Hint 2: there was none a moment ago</summary>

`put_new` can say `False` although `get` found nothing a moment ago. Then there is an entry now, and it has to be looked at like the others. Which form of loop does this without extra code?

</details>

## Explanation

This is called *optimistic* concurrency. Nobody takes a lock. One does the work, which may take an hour, writes new files under new names, and only at the end tries to put them into the log. This last step is a single small write, and the store decides who comes first. All the files of a change become valid in the same moment, or none of them does.

It is worth looking closely at who may go behind whom. Two that only add files do not disturb each other. One that adds and one that tidies up do not either: the new file was not there when the tidying began, and it is not touched. Two that remove the same file do, because each of them has written its rows anew in another file. The base counts here, and not the state at the end. A program that compares with the newest version only, and finds that `b` "is not there any more", can go wrong in the other direction and remove nothing while it adds `b2`.

The rule here is the loosest that keeps the rows right. There are stricter ones. If somebody deletes all orders of a customer while another process adds a file with a new order of the same customer, the result depends on what one wants to promise. Delta Lake has a setting for it.

Files that were removed stay in the store, because old versions need them. This makes it possible to look at the table as of yesterday, and it has to be cleaned up at some point. A process that breaks off before its commit leaves files that no entry names. They do no harm and only cost space.

With thousands of entries, reading the log takes long. So every now and then a *checkpoint* is written with all files of one version. Iceberg goes another way: each version has a complete list, and one pointer to the newest list is replaced in a single step. The store of Amazon, S3, has been able to write only if nothing is there since 2024. Before that, one needed a small database next to it.

## Afterwards

<details>
<summary>How do Delta Lake and Iceberg make a transaction out of many files?</summary>

New files are written first and are not part of the table. Then a single small write, which can only succeed for one of several rivals, makes all of them valid at once.

</details>

<details>
<summary>Two jobs finish at the same moment. When can both changes go into the table?</summary>

If they do not remove the same file. Each of them has rewritten the rows of the files that it removes, and if both did this for one file, its rows would be there twice.

</details>

<details>
<summary>Why can you read a table of this kind as it was last week?</summary>

The files are never changed, and removed ones stay for a while. The log up to an old number says which files belonged to the table then.

</details>
