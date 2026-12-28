---
name: python-parse-image-reference
title: The name that means another image tomorrow (tags and digests)
tags: [docker, parsing, reproducibility]
difficulty: Intermediate
---

## Statement

`FROM python:3.12` worked in March, and in June the same line builds something else. A *tag* such as `3.12` is a label that its owner can stick on another image at any time. A *digest*, `sha256:` with 64 digits behind it, is computed from the content, so it always means the same image. Before you trust a list of images, you want to know which kind of name each one has.

A reference has up to four parts:

```text
localhost:5000 / team/app : 1.4 @ sha256:9f86…
registry         name       tag   digest
```

What is left out has a meaning: without a registry it is `docker.io`, and without tag and digest the tag is `latest`. On `docker.io`, a name without a `/` belongs to the folder `library`.

Write two functions.

- `parse(reference)` returns a dictionary with the keys `"registry"`, `"name"`, `"tag"` and `"digest"`, with everything filled in that was left out. A digest without a tag has the tag `None`. Without a digest, `"digest"` is `None`.
- `moving(references)` returns the references without a digest, in their order.

### Example

```python
digest = "sha256:" + "9f86d081" * 8
for reference in ("python", "localhost:5000/app", "ghcr.io/team/app:1.4"):
    print(parse(reference))
print(parse("team/app@" + digest)["tag"])
print(moving(["python:3.12", "python:3.12@" + digest, "redis"]))
```

```text output
{'registry': 'docker.io', 'name': 'library/python', 'tag': 'latest', 'digest': None}
{'registry': 'localhost:5000', 'name': 'app', 'tag': 'latest', 'digest': None}
{'registry': 'ghcr.io', 'name': 'team/app', 'tag': '1.4', 'digest': None}
None
['python:3.12', 'redis']
```

The port in the second one is not a tag, although a colon stands in front of it.

### Rules

- The part before the first `/` is a registry if it contains a `.` or a `:`, or if it is `localhost`. Otherwise it belongs to the name: `team/app` lies on `docker.io`.
- `library/` is put in front only if the registry is `docker.io`, also if it was written out: `docker.io/python` is `python`.
- A digest has the form `sha256:` and exactly 64 digits from `0-9a-f`. If something else stands behind the `@`, raise a `ValueError`.
- Tag and digest can both be there. Then both are returned, and the digest decides which image it is.
- Apart from the digest, you may trust that a reference is well formed.

### Hints

<details>
<summary>Hint 1: from which side?</summary>

A colon can stand in two places: before a port, and before a tag. A `/` always follows a port. Can one ever follow a tag?

</details>

<details>
<summary>Hint 2: one part after the other</summary>

Take off the digest first, at the `@`. It contains a colon itself. Then the registry, at the first `/`. If there is still a colon in what is left, it can only be the one before the tag.

</details>

## Theory

### Why a digest cannot move

The digest is the SHA-256 of a small file, the *manifest*, which lists the digests of all layers. If one byte in one layer changes, its digest changes, so the manifest changes, and so does its own digest. Nobody can put another content under the same digest. Whoever downloads the image computes it again and notices any difference.

A tag is an entry in a table of the registry: name to digest. `latest` has no special meaning in it. It is the name that is used if you do not write one, and it is not always the newest version.

## Explanation

To cut from the wrong side is the classic mistake here: `reference.split(":")` makes the image `localhost` with the tag `5000/app`. If parts are nested in a text, look for the one sign that can be found without doubt, cut there, and go on with the pieces.

In a Dockerfile, write both: `python:3.12@sha256:…`. The tag is for people, the digest for the machine. Docker ignores the tag then, so a comment that has become wrong does no harm. Tools such as Renovate or Dependabot propose a change when the tag has moved on, and you decide when to take it.

The digest of an image for several kinds of processors belongs to a list, in which each kind has its own manifest. So the same digest works on two machines with different processors, and still leads to different layers.

Fixing the image does not fix everything. `RUN apt-get install` inside of the Dockerfile still takes what is there on that day.

## Afterwards

<details>
<summary>What is the difference between a tag and a digest?</summary>

A tag is a label that can be moved to another image. A digest is computed from the content and always means the same one.

</details>

<details>
<summary>What does <code>latest</code> mean?</summary>

Only that no tag was written. It is an ordinary tag, and it need not point at the newest version.

</details>

<details>
<summary>How do you see whether the colon in <code>host:5000/app</code> begins a tag?</summary>

A `/` follows, so it is a port. A tag is always at the end of the reference or right before the `@`.

</details>
