The tests start the program with the path of the snapshot. It reads the whole history from standard input, a change on each line, and replaces the snapshot:

```
$ printf 'x=1\ny=2\nx=3\ndelete y\n' | ./compaction snapshot
$ cat snapshot
x=3
```

- Keys are lowercase letters and digits. A value is everything behind the first `=`, and it can be empty.
- The snapshot has a line `key=value` for each key that is left, in any order. What an older snapshot had does not matter.
- Status 0 means that the new snapshot is in its place and stays there after a power cut: `fsync` has returned for the file before it got its name, and for the directory after that.
- When something fails, the old snapshot is still there and whole, nothing else is left in the directory, and the status is 1.
- The program can be killed at any moment. Then too there is the old snapshot or the new one, whole. A file that was left lying around does not disturb the next run.
- Who has opened the old snapshot can go on reading it.
