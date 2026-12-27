---
name: python-errors-try-except-else-finally
title: All of the file, or none of it
tags: [python, errors, files]
difficulty: Intermediate
---

## Statement

A training run writes its state into `model.json` every ten minutes. Once, the disk is full in the middle of it. Now there is half a file, and the good one from ten minutes ago was overwritten. Both are lost.

The way out: write everything into another file next to it. Only when it is complete, put it in the place of the old one, in a single step. Whatever goes wrong before that, the old file is still there.

Write `write_safely(path, pieces)`. `path` is a `pathlib.Path`, and `pieces` hands out strings, one after the other, that make up the new content. Write them into a temporary file in the same folder, then replace `path` with it.

If anything goes wrong, `path` stays as it was, the temporary file is removed, and the error comes out as it is. Return the number of characters written.

### Example

```python
import tempfile
from pathlib import Path

folder = Path(tempfile.mkdtemp())
file = folder / "model.json"
print(write_safely(file, ['{"step": ', "100}"]), file.read_text())

def broken():
    yield '{"step": '
    raise OSError("no space left")

try:
    write_safely(file, broken())
except OSError as problem:
    print(problem)
print(file.read_text(), [f.name for f in folder.iterdir()])
```

```text output
13 {"step": 100}
no space left
{"step": 100} ['model.json']
```

### Rules

- `path` may not exist yet.
- After an error of any kind, also a Ctrl+C, no other file is left in the folder.
- Write the pieces as they come, without collecting them first.

### Hints

<details>
<summary>Hint 1: the single step</summary>

`os.replace(old, new)` puts one file in the place of another. Within a folder, this happens at once: everybody sees either the old or the new one.

</details>

<details>
<summary>Hint 2: a name for the temporary file</summary>

It has to be in the same folder. `path.with_name(path.name + ".tmp")` gives a neighbor.

</details>

<details>
<summary>Hint 3: when do you tidy up?</summary>

Only if something went wrong. Which part of `try` runs after an error, and how do you let the error go on afterwards? And which errors does `except Exception` not catch?

</details>

## Theory

### The four parts

```python
try:
    ...        # may fail
except ValueError:
    ...        # only after this error
else:
    ...        # only if there was none
finally:
    ...        # in any case
```

`else` keeps the `try` small: what stands there runs only after a success, and its own errors are not caught here. `finally` is for what has to happen either way. A `raise` with nothing behind it, inside of an `except`, lets the same error go on, with its whole story.

### What *at once* means

A file system keeps a table from names to files. `os.replace` changes one line in it. There is no moment in which half a file has the name. Copying, in contrast, writes the content piece by piece under the final name, which is what we want to avoid.

This works only within one file system. Between two disks, the content has to be copied, and `os.replace` refuses. So the temporary file must be next to the target and not in `/tmp`.

## Explanation

`except BaseException` is right here, although one should not normally write it: the program tidies up and lets the error go on with `raise`. A Ctrl+C is a `KeyboardInterrupt`, and it is no `Exception`, on purpose, so that a careless `except Exception` does not swallow it.

`missing_ok=True` is needed, since the error may have come before the temporary file was made, for instance if the folder does not exist.

One gap is left. The operating system keeps what is written in memory for a while. If the power fails in this time, the name may already point to the new file and its content be missing. Databases call `os.fsync(file.fileno())` before they replace, which waits for the disk.

`torch.save` writes to the given name directly. For long runs it pays to save to a neighbor and replace.

## Afterwards

<details>
<summary>How do you overwrite a file so that it is never half written?</summary>

Write into a temporary file in the same folder, and then put it in the place of the old one with `os.replace`.

</details>

<details>
<summary>What does a `raise` without anything behind it do in an `except`?</summary>

It lets the error that was caught go on as it is, with its whole traceback.

</details>

<details>
<summary>Which errors does `except Exception` not catch?</summary>

`KeyboardInterrupt` and `SystemExit`, among others. They come directly from `BaseException`, so that a program can be stopped.

</details>
