---
name: python-content-hash-and-cache-path
title: A store where the content is the name
tags: [files, hashing]
difficulty: Intermediate
---

## Statement

Git keeps every version of every file, and yet a repository is small. Its trick: a content is stored under its own *hash*. Two files with the same content have the same name, so they are stored once. A content that changes gets a new name, so nothing is ever overwritten. Docker images, uv's cache and many stores for data sets work in the same way.

Write a class `Store(root)` that keeps contents in the folder `root`:

- `put(data)` stores the `bytes` and returns their SHA-256 as a text of 64 hexadecimal digits. If the content is there already, nothing is written.
- `get(digest)` returns the content. If there is none, it raises a `KeyError`. If the file on the disk no longer has this hash, because the disk is broken or somebody has edited it, it raises a `ValueError`.
- `digest in store` says whether the content is there.

The content with the digest `2cf24dba…` lies in the file `root/2c/f24dba…`: the first two digits are a folder, and the other 62 are the name.

### Example

```python
import tempfile

store = Store(Path(tempfile.mkdtemp()))
a, b = store.put(b"hello"), store.put(b"hello")
print(a[:12], a == b, store.get(a))
print("0" * 64 in store)
print([str(p.relative_to(store.root))[:9] for p in store.root.glob("*/*")])
```

```text output
2cf24dba5fb0 True b'hello'
False
['2c/f24dba']
```

### Rules

- `root` is a `Path` and stays available as `store.root`. The folder may be missing at first.
- All that the store knows lies in the folder. A second `Store` with the same root sees the same contents.
- A `KeyError` or `ValueError` comes also if the digest is not a proper one, such as `"../x"`. No file outside of `root` is ever read.

### Hints

<details>
<summary>Hint 1: one place for the path</summary>

All three methods need the way from a digest to its file. Give it a method of its own.

</details>

<details>
<summary>Hint 2: when is a content the right one?</summary>

You know what its hash has to be: it is its name. So `get` can check what it has read, without storing anything else.

</details>

## Theory

### The name says what is inside

Usually, a name such as `data.csv` says where something is, and its content can change at any time. If the name is the hash of the content, then:

- *It cannot change.* Another content would have another name. So whoever has a digest in a report or in a log knows exactly which bytes were meant, years later.
- *It checks itself.* Read it, hash it, compare it with the name.
- *Nothing is stored twice*, without anybody having to look for copies.
- *It can be kept forever.* A cache never has to ask whether a copy is still up to date.

What is missing is a name for people. For this, one keeps a small table beside it, such as "training data of March → 2cf24d…". In Git, that is what branches and tags are.

### Why the two digits?

A folder with a million files is slow to list on many systems. Two hexadecimal digits make 256 folders, and since hashes look random, the files are spread evenly.

## Explanation

`put` looks first and writes only if the file is missing. That saves time, and it means that a content that is right is never touched again. To be safe against a crash in the middle of writing, a real store writes under a temporary name first, as in [a download that proves itself](python-verify-artifact-hash).

Changing one letter in a file of 2 GB stores another 2 GB. Tools for large data cut the file into pieces first and store each one by itself.

A store like this only grows. To clean it up, one lists all digests that are still used somewhere, and deletes the rest.

## Afterwards

<details>
<summary>What does one gain by storing a content under its hash?</summary>

The same content is stored once, a name always means the same bytes, and every read can check itself.

</details>

<details>
<summary>How do you change a file in such a store?</summary>

You do not. The new content gets a new name, and the table that says which digest is the current one is changed.

</details>
