The tests start your program with a folder. It prints a line for each entry below it, and then one for each file that has several names there:

```
$ ./hard-links tree
folder 4096 2 1837 tree/notes
file 120 2 1840 tree/notes/a
file 120 2 1840 tree/b
link 7 1 1845 tree/latest
same tree/b = tree/notes/a
```

- The first lines are type, size, link count, inode number and path, with one space between them. The path begins with the folder as it was given. The folder itself has no line.
- The types are `file`, `folder`, `link` for a symbolic link, and `other`.
- A symbolic link is an entry like any other: its line tells about the link itself, and it is never followed.
- `same` is followed by all names in this tree that lead to one regular file, with ` = ` between them. Two names lead to the same file when both device and inode number are equal.
- The order of the lines and of the names is up to you.
- What cannot be read is reported on standard error. Everything else is still printed, and then the program ends with status 1. Otherwise it ends with status 0.

No name in the tests has a line break in it, and no path is longer than 4000 bytes.
