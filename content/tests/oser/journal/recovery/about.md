The tests start the program and read what it prints. They write a journal with your `append` of the [step before](S02a.md), cut or damage a copy, and look at what is recovered:

```
$ ./recovery append colors.log red blue green
$ ./recovery recover colors.log
0 1 "red"
19 2 "blue"
39 3 "green"
complete
$ truncate -s 50 colors.log
$ ./recovery recover colors.log
0 1 "red"
19 2 "blue"
partial at 39
```

- `recover` prints the whole records from the beginning, as `list` did, and then one of these lines: `complete`, `partial at` with the byte where the unfinished last record begins, or `damaged at` with the byte where the first damaged record begins.
- It ends with status 0 for `complete` and `partial`, and with status 1 for `damaged`. After a damaged record it does not go on.
- It only reads: the journal stays as it is.
- Damage in the middle counts as damage wherever it is, also in the length of a record. The last record may look unfinished then, but it is not the last one.
- A last record that has all its bytes and wrong ones could be either. The tests do not ask.

You need your code of the step before here. Copy it into this file, or keep it in a file beside this one and include it. What a failed `fsync` means comes back in the [last step](S02-final.md).
