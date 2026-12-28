---
name: python-verify-artifact-hash
title: A download that proves itself
tags: [files, hashing]
difficulty: Intermediate
---

## Statement

A file of 2 GB comes over the network in pieces. The connection can break in the middle, a proxy can cut it short, somebody can have replaced the file. A program that finds `model.bin` in its folder the next day cannot see any of this. So a careful download makes a promise: if the file has its final name, it is complete, and it is the right one.

Write `save_checked(chunks, target, sha256)`. `chunks` gives the content as `bytes`, piece by piece. Write them to a temporary file in the same folder, whose name is that of the target with `.part` at the end. Compute the SHA-256 on the way. Only if it is the expected one, move the file to `target`. Otherwise, delete the temporary file and raise a `ValueError`.

### Example

```python
import hashlib, tempfile

folder = Path(tempfile.mkdtemp())
right = hashlib.sha256(b"hello world").hexdigest()
save_checked([b"hello ", b"world"], folder / "a.txt", right)
try:
    save_checked([b"hello "], folder / "b.txt", right)
except ValueError:
    print("cut short")
print(sorted(p.name for p in folder.iterdir()))
```

```text output
cut short
['a.txt']
```

### Rules

- The whole content is never in memory at once. Each piece is written before the next one is asked for.
- If `chunks` itself raises an error in the middle, the temporary file is deleted too, and the error goes on to the caller.
- A file that already exists at `target` stays untouched if the new one is wrong, and is replaced if it is right.
- The letters of `sha256` may be large or small.

### Hints

<details>
<summary>Hint 1: hashing piece by piece</summary>

`h = hashlib.sha256()` makes an empty hash, `h.update(piece)` feeds it, and `h.hexdigest()` gives the result, the same as for all the pieces at once.

</details>

<details>
<summary>Hint 2: cleaning up in every case</summary>

There are two ways to fail: a wrong hash and an error in the loop. A `try` around both, with `except: … raise`, needs the cleaning up only once.

</details>

<details>
<summary>Hint 3: moving</summary>

`Path.replace` moves a file onto another name in a single step. Nobody can ever see half of it, as long as both lie in the same file system. That is why the temporary file stands in the same folder.

</details>

## Theory

### What a hash proves

SHA-256 turns any content into 256 bits. If a single bit of the content changes, about half of these bits do. Nobody has ever found two contents with the same SHA-256. So if the number is right, the content is right, wherever it came from.

This moves the question of trust. You need not trust the server, the proxy or the disk. You need to trust the place where you got the *hash*. That is why a lock file holds it, and why it lies in your repository.

### Why the hash is checked before the move

After the move, other programs may use the file at once. Between "it is there" and "it is wrong, delete it", one of them can have loaded it already.

## Explanation

The loop does two things with each piece, `write` and `update`. So the file is read from the network once and never again from the disk.

The `except BaseException` in the solution also catches Ctrl+C. After cleaning up, `raise` lets the same error go on. A bare `except` that swallows the error would hide a broken download.

Whoever compares hashes in a place where an attacker can measure times uses `hmac.compare_digest`. For a public file, `==` is fine.

## Afterwards

<details>
<summary>Why write a download to a temporary name first?</summary>

So that the final name exists only when the content is complete and checked. Any other program that finds the file can rely on it.

</details>

<details>
<summary>What do you have to trust if you check the hash of a download?</summary>

Only the source of the hash, such as the lock file in your repository. Server, network and disk may do what they want: a wrong content gives another hash.

</details>
