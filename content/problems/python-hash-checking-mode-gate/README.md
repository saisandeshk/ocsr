---
name: python-hash-checking-mode-gate
title: One package without a hash, and the lock is open (hash checking)
tags: [python, packaging, security]
difficulty: Intermediate
---

## Statement

A list of packages can say not only which version you want, but also the hash of the file that must arrive:

```text
numpy==2.1.0 \
    --hash=sha256:1111… \
    --hash=sha256:2222…
tqdm==4.66.1 --hash=sha256:3333…
```

If somebody replaces a file on the server, its hash is another one, and the installer refuses. A package can have several hashes, one for each kind of computer. All this is worth nothing if a single line has no hash. Any package can run its own code while it is installed, so one unchecked package is a door for everything. `pip` therefore knows only all or nothing: as soon as one line has a hash, every line needs one, and an exact version too.

Write two functions.

- `read_list(text)` reads such a list. It returns a list of pairs `(package, hashes)` in the order of the text: the package as it is written, such as `"numpy==2.1.0"`, and the list of its hashes, such as `["sha256:1111…"]`.
- `refused(packages, arrived)` returns the names of all packages that must not be installed, in their order. `packages` is what `read_list` returns. `arrived` is a dictionary from a name, such as `"numpy"`, to the hash of the file that has arrived.

### Example

```python
text = r"""
# for the model
numpy==2.1.0 \
    --hash=sha256:11 --hash=sha256:22
tqdm==4.66.1 --hash=sha256:33   # shows how far it is
"""
packages = read_list(text)
print(packages)
print(refused(packages, {"numpy": "sha256:22", "tqdm": "sha256:99"}))
more = packages + [("helper==0.1", []), ("tool>=2", ["sha256:44"])]
arrived = {"numpy": "sha256:22", "tqdm": "sha256:33", "helper": "sha256:55"}
print(refused(more, {**arrived, "tool": "sha256:44"}))
```

```text output
[('numpy==2.1.0', ['sha256:11', 'sha256:22']), ('tqdm==4.66.1', ['sha256:33'])]
['tqdm']
['helper', 'tool']
```

### Rules

- A backslash at the end of a line, also with blanks behind it, means that the next line belongs to it. Empty lines and everything from a `#` on are left out. No line with a backslash at its end has a comment.
- A package has the form `name==version`, `name>=version` or only `name`, without blanks. The name consists of letters, digits, `-`, `_` and `.`.
- If no package has a hash, nothing is checked, and `refused` returns an empty list.
- If at least one has a hash, a package is refused if one of these holds: it has no hash, its version is not fixed with `==`, nothing has arrived for it, or what has arrived has none of its hashes.
- Nothing that is passed in gets changed.

### Hints

<details>
<summary>Hint 1: first the lines, then the words</summary>

Put the lines together that belong together, before you look at what is in them. After that, each line is a row of words, and the first word is the package.

</details>

<details>
<summary>Hint 2: two questions</summary>

First ask about the whole list: is there any hash at all? Only then ask about each package. Which of the four conditions follows from another one if you write them in a clever way?

</details>

## Theory

### What a hash proves, and what not

If the hash is right, the file is the one that was there when the list was made. It does not say that this file is harmless. If a package was bad from the beginning, its hash is that of a bad package.

So the protection is against *change*: a server that was broken into, a proxy in between, an author whose account was stolen and who seems to publish the same version again. For that, the list with the hashes must come over another way than the files, for example in your repository.

### Why a range and a hash do not go together

`tool>=2` means "whatever is newest". A hash belongs to one file. On the day on which version 3 comes out, the file is another one, and the installation fails, although nobody has attacked anything. So a hash without an exact version is a mistake in the list, and it is better to say so at once.

## Explanation

`pip` turns this mode on by itself as soon as it finds a hash, and `--require-hashes` turns it on in any case. Use the option: a list from which somebody has deleted *all* hashes looks to `pip` like a list that never had any. Here, too, `refused` returns an empty list, and this is the weak spot of the rule.

The packages that your packages need belong in the list too, with their hashes. Nobody writes this by hand. `uv pip compile --generate-hashes` or `pip-compile --generate-hashes` make it, and a `uv.lock` contains the hashes from the start.

It is the same rule as with [an image and its digest](python-parse-image-reference), and with [a download that proves itself](python-verify-artifact-hash): fix the content, not only the name.

## Afterwards

<details>
<summary>Why does <code>pip</code> demand a hash for every package as soon as one has it?</summary>

Each package can run code while it is installed. A single one that is not checked could change all the others.

</details>

<details>
<summary>Against what does a hash in the list protect, and against what not?</summary>

Against a file that was exchanged after the list was made. Not against a package that was bad already when the list was made.

</details>

<details>
<summary>Why can one package have several hashes?</summary>

There are several files for the same version, for different systems and versions of Python. The one that arrives has to match one of them.

</details>
