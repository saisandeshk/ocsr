---
name: python-diff-manifests
title: Changed, or only moved?
tags: [files, dictionaries]
difficulty: Intermediate
---

## Statement

The score has dropped since last week, and the data set has changed. What exactly is different? You have no copy of the old data, but you have its *manifest*: a dictionary from each path to the hash of the file. Two manifests are enough to answer the question. And since they hold hashes, they show more than a comparison of names could: whether a file is really gone, or lies somewhere else now.

Write `diff(old, new)`. It returns a dictionary with four sorted lists:

- `"changed"`: paths that stand in both, with different hashes.
- `"moved"`: pairs `(old_path, new_path)`: the old path is gone, the new path is new, and the content is the same.
- `"removed"`: paths that are gone and did not move.
- `"added"`: paths that are new and did not move there.

### Example

```python
old = {"a.png": "11", "b.png": "22", "c.png": "33", "d.png": "44"}
new = {"a.png": "11", "b.png": "99", "cats/c.png": "33", "e.png": "55"}
for kind, paths in diff(old, new).items():
    print(kind, paths)
```

```text output
changed ['b.png']
moved [('c.png', 'cats/c.png')]
removed ['d.png']
added ['e.png']
```

### Rules

- Several files may have the same content. If, for one hash, some paths are gone and some are new, pair them up in sorted order: the first with the first, the second with the second. What is left over on one side is removed or added.
- A path that stands in both manifests never moves. If a file was copied and the old one is still there, the copy is an added file.
- The keys of the result come in the order of the list above.

### Hints

<details>
<summary>Hint 1: three groups first</summary>

`old.keys() - new.keys()` are the paths that are gone, `new.keys() - old.keys()` the new ones, and `old.keys() & new.keys()` those that stand in both. Moving concerns only the first two.

</details>

<details>
<summary>Hint 2: who has this content?</summary>

For each new path, you want to know at once whether a path that is gone had the same hash. A dictionary from the hash to a list of paths answers that. Take a path out of the list when it has found its partner.

</details>

## Theory

### Why hashes are enough

A path is only a name. The hash stands for the content. If two hashes are equal, the contents are equal, so a file that vanishes here and appears there with the same hash has been moved, and nothing in it has changed. Without hashes, a renamed folder with 1,000 images looks like 1,000 lost and 1,000 new images.

The other direction does not hold. A file that was moved *and* edited shows up as one removed and one added file. Git compares the contents of such pairs and calls it a rename if more than half is the same. For this, it needs both files, and not only their hashes.

## Explanation

The solution goes through the new paths in sorted order and takes for each the first path that is gone and has the same content. Because the lists were filled in sorted order too, the pairs come out as the rules want them.

It is worth looking at `changed` first. Added and removed files are visible in any listing. A changed file under an old name is what nobody expects, and labels that were edited in place are a common reason for a score that drops.

## Afterwards

<details>
<summary>How can two manifests tell that a file was moved?</summary>

A path is gone, another one is new, and both have the same hash. So the content is the same under another name.

</details>

<details>
<summary>What do you have to keep to find out later how a data set has changed?</summary>

Its manifest: every path with the hash of the file. The old data itself is not needed to see which files differ.

</details>
