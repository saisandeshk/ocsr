---
name: python-directory-manifest
title: One number for a whole folder
tags: [files, hashing]
difficulty: Intermediate
---

## Statement

A data set is 4,000 images in a tree of folders. You want to write one short text into the report of an experiment that says exactly which data it was. For a single file, that is its SHA-256. For a folder, one needs a list first, the *manifest*: every file with its own hash. The hash of this list is the number for the whole folder.

Write

- `manifest(folder)`: a dictionary from the path of each file to its SHA-256, as 64 hexadecimal digits. The paths are relative to `folder`, with `/` between the parts, such as `"cats/001.png"`. All files in all folders below count.
- `fingerprint(files)`: the SHA-256 of a manifest. Two manifests with the same entries give the same number, whatever the order of the entries is. Two that differ in any path or any hash give different numbers.

For the fingerprint, hash this text, encoded as UTF-8: for each file in the order of the sorted paths, one line `<hash>  <path>`, with two spaces in between and a line break at the end of *each* line. That is the form that `sha256sum` prints.

### Example

```python
import tempfile

data = Path(tempfile.mkdtemp())
(data / "cats").mkdir()
(data / "cats" / "001.txt").write_bytes(b"meow")
(data / "read.me").write_bytes(b"two files")
files = manifest(data)
for path, digest in sorted(files.items()):
    print(digest[:16], path)
print(fingerprint(files)[:16])
```

```text output
404cdd7bc109c432 cats/001.txt
177c933ae9a51b29 read.me
2bc55119ea221803
```

### Rules

- Only files count. An empty folder leaves no trace.
- Files whose name begins with a dot count like all others.
- `folder` is a `Path`. An empty folder gives an empty dictionary, and the fingerprint of an empty dictionary is the SHA-256 of no bytes.

### Hints

<details>
<summary>Hint 1: every file below a folder</summary>

`folder.rglob("*")` goes through everything below, folders included. `path.is_file()` tells them apart.

</details>

<details>
<summary>Hint 2: a path that is the same everywhere</summary>

`path.relative_to(folder)` cuts off the beginning, and `.as_posix()` writes it with `/`, on Windows too.

</details>

## Theory

### Why not hash all contents in a row?

That would be shorter: read all files in sorted order and feed them into a single hash. But then the folder with the files `ab` and `c` has the same number as the one with `a` and `bc`: both give the bytes `abc`. The borders between the files are lost, and so are their names. Rename `cats` to `dogs`, and nothing changes in the number, though all labels are wrong now.

Whenever several things go into one hash, the text that is hashed must say where one ends and the next one begins. Here, each hash has 64 digits, and each path ends with a line break.

### Why sorted?

The order in which a system lists its files is not fixed. It depends on the file system and on the order in which the files were created. Without sorting, two copies of the same data would have two numbers.

## Explanation

Two levels of hashes have a further use. If the fingerprint of today differs from that of last week, a comparison of the two manifests says *which* files changed, without the old data being there. That is the [next problem](python-diff-manifests).

A manifest takes long to compute for large data, because every byte is read. Tools therefore remember size and time of each file, and only hash again where one of these has changed.

A path with a line break in it could imitate two entries. `sha256sum` marks such names with a backslash. For data that comes from strangers, one refuses them.

## Afterwards

<details>
<summary>Why must the names of the files go into the fingerprint of a folder, and not only their contents?</summary>

Without the names, a renamed folder or two swapped files are not noticed. And the border between two files is lost: `ab` + `c` gives the same bytes as `a` + `bc`.

</details>

<details>
<summary>Why does one sort before hashing a list of files?</summary>

The system lists files in no fixed order. Sorted, the same data gives the same number on every machine.

</details>
