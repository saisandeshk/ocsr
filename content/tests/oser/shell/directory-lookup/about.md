The tests run your program as `list <directory>`, or as `list` for the current one. It prints a line for every entry, its kind and then its name, in any order:

```
file notes
directory src
link latest
```

- The kinds are `file`, `directory`, `link` for a symbolic link wherever it leads, and `other` for everything else.
- `.` and `..` are left out. Other names that begin with a dot are printed.
- Only the entries of this one directory are printed, not what lies below them.
- When the directory cannot be opened, or reading it fails halfway, the program says so on standard error and ends with status 1.
- The directory is closed in every case.

Read it with `opendir`, `readdir` and `closedir`. The tests put their own in place of these, to try what rarely happens: a `readdir` that does not know the kinds, that fails, or that uses the same memory for every entry.

The traces and the comparison with `ls -l` are for you: the tests do not look at them.
