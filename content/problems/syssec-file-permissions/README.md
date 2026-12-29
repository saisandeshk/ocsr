---
name: syssec-file-permissions
title: "Owner, group, everybody: the first that fits decides (file permissions)"
tags: [security, operating systems, access control]
difficulty: Beginner
---

## Statement

Every time a program opens a file, the kernel of a Unix system looks at nine bits and says yes or no. The bits have been the same for fifty years, and still they surprise people: a file that everybody may read cannot be opened, and one that nobody may touch gets deleted by a stranger.

A `Node` is given in the starter, a file or a directory, with its `owner`, its `group` and its `mode`. The last nine bits of the mode are three groups of three, for the owner, for the members of the group, and for all others. In each group, 4 means read (`r`), 2 write (`w`) and 1 execute (`x`). In `0o750`, the owner has 7 = 4 + 2 + 1, the group has 5 = 4 + 1, and the others have nothing.

A `User` has a `name` and a set of `groups`. A `tree` is a dictionary from absolute paths to nodes. It always has the root `"/"`.

- `allowed(user, node, want)` returns whether the user has all the rights in `want`, a string such as `"r"` or `"rw"`, on this node. Exactly one of the three groups of bits is asked: that of the owner if the user is the owner. Otherwise that of the group if the user is a member. Otherwise the last one.
- `blocked_at(user, path, want, tree)` returns where it fails to use this path, or `None` if it does not. The user needs `x` on every directory above it, from the root down, and `want` on the path itself. Return the first path on this way where a right is missing.
- `may_delete(user, path, tree)` returns whether the user may delete the file. This is a change of the *directory* that contains it, and needs `w` and `x` there, and `x` on all directories above. The file's own bits are not asked.

### Example

Bo is in the group `staff`, and tries to use two files that belong to Ada.

```python
tree = {
    "/": Node("root", "root", 0o755),
    "/home": Node("root", "root", 0o755),
    "/home/ada": Node("ada", "staff", 0o700),
    "/home/ada/open.txt": Node("ada", "staff", 0o777),
    "/team": Node("root", "staff", 0o770),
    "/team/plan.txt": Node("ada", "staff", 0o007),
}
bo = User("bo", {"staff"})
print(blocked_at(bo, "/home/ada/open.txt", "r", tree))
print(blocked_at(bo, "/team/plan.txt", "r", tree))
print(may_delete(bo, "/team/plan.txt", tree))
```

```text output
/home/ada
/team/plan.txt
True
```

The first file is open to everybody, and its directory is not. The second is open to everybody *but* the group, and Bo is in the group. Bo can delete it all the same.

### Rules

- The user with the name `"root"` may do everything. For them `allowed` is `True`, `blocked_at` is `None` and `may_delete` is `True`.
- If a directory has the *sticky* bit, `0o1000`, only the owner of the file or the owner of the directory may delete a file in it. The rights on the directory are needed as well.
- An empty `want` asks for nothing, and `allowed` is `True`. In `blocked_at` the directories above are still asked.
- Every path that is asked for is in the tree, and so are all directories above it. Paths have no slash at the end. `may_delete` is never asked for `"/"`.

### Hints

<details>
<summary>Hint 1: move the bits into place</summary>

`node.mode >> 6` has the three bits of the owner at its end, and `>> 3` those of the group. How do you ask whether *all* the bits that are wanted are among them?

</details>

<details>
<summary>Hint 2: the first that fits</summary>

Written with `or`, "the owner has it, or the group has it, or all have it" would let the owner in through the rights of the others. Which kind of `if` looks at one of them only?

</details>

<details>
<summary>Hint 3: from the root down</summary>

The directories above `/home/ada/open.txt` are `/`, `/home` and `/home/ada`. `pathlib.PurePosixPath(path).parents` gives them from the bottom to the top.

</details>

## Theory

### What the bits mean on a directory

A directory is a list of names, each with the place of its file. So `r` allows to read the list, and `w` to change it: to add, rename and remove names. With `x` one may go through it, to a name that one knows. A directory with `--x` is a room without a light: whoever knows where something lies can get it, and nobody can look around.

Deleting removes a name from the list. The file itself is not touched, so its bits do not matter. For a directory in which everybody writes, such as `/tmp`, this would be a disaster, and the sticky bit was given its present meaning for that.

## Explanation

Only one group of bits is asked, and the one that fits first. So the mode `0o007` shuts the group out of a file that is open to all others. That looks like a mistake and is useful at times: with a group called `guests`, it is the only way in these nine bits to say "everybody but them".

There is a second lesson in `blocked_at`. The right to a file depends on the whole way to it. If somebody asks "who can read this?", the mode of the file is not the answer.

A program that first asks and then opens has a gap in between. In that moment, somebody can put another file in the place of the first. So a careful program does not call `access` before `open`. It opens, and lets the kernel refuse. Asking and doing have to be one step, and only whoever guards the door can do that.

A real system asks more. The owner of a program can lend their rights to whoever starts it (the bit *setuid*). Lists for single users, called ACLs, come between the owner and the others. And the power of root has been divided into some forty *capabilities*, so that a web server can get the one right to open port 80, and no other.

## Afterwards

<details>
<summary>A file has the mode 0o777. Can everybody read it?</summary>

Only those who may go through every directory above it. That takes `x` on each of them.

</details>

<details>
<summary>Which right does one need to delete a file?</summary>

Write and execute on the directory that contains it. The bits of the file itself are not asked. With the sticky bit on the directory, one must also own the file or the directory.

</details>

<details>
<summary>A user is a member of the file's group, and the mode is 0o604. May they read the file?</summary>

No, unless they own it. The bits of the group are asked, and they are 0. The 4 for all others does not count for members.

</details>
