The tests call this function:

```cpp
/* The fewest insertions, deletions and substitutions of one byte that turn
   one word into the other. */
std::size_t edit_distance(std::string_view a, std::string_view b);
```

They also run your program with a word, a limit and a file. The words of the file are separated by spaces and line breaks. For each one whose distance is not above the limit, the program prints the word, a space and the distance, in the order of the file. A word that is there twice is printed twice:

```console
$ echo 'cat cart cut dog' > words
$ ./near cat 1 words
cat 0
cart 1
cut 1
```

A file that cannot be opened is a message on standard error and status 1. No word is longer than 64 bytes. Capital and small letters are different.
