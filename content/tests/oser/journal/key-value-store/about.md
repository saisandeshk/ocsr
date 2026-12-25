The tests start the program in a directory of its own, once for each command. Everything it keeps is in files of the current directory.

```
$ ./kv put color red
$ ./kv put color blue
$ ./kv compact
$ ./kv get color
blue
$ ./kv delete color
$ ./kv get color
$ echo $?
1
```

- `get` prints the value and a newline. When the key is not there it prints nothing and ends with status 1.
- Everything that worked ends with status 0, also a `delete` of a key that is not there. Everything else that goes wrong, such as a failed `fsync` or a wrong command, ends with status 2, a message on standard error and nothing on standard output.
- A key has 1 to 1,000 bytes, a value 0 to 100,000. Others are refused.
- Status 0 from `put`, `delete` and `compact` is a promise: a power cut right after it takes nothing away.
- `put` and `delete` add their record to the end of one file, the journal. The names and the layout of all files are up to you, but a value stands in them byte for byte.
- After `compact` the files hold each key that is there once. Overwritten and deleted values take no more room.
- The program can be killed at any moment, also in the middle of a `write`. What was confirmed before stays, the interrupted command has happened or not, and all commands go on working.
- A journal whose last record is not all there is normal after that. A damaged record in front of others is not: then each command ends with status 2.

The power cut is not a real one. The tests look at the order of your writes, renames and `fsync` calls. They do not cover a disk that lies about `fsync`, or two processes at the same time.

The saved journal, the patch to another implementation, and whether the [skip list](S02d.md) and the [Bloom filter](S02e.md) are worth it here are for you to judge.
