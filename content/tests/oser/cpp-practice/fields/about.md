The tests call this function:

```cpp
std::vector<std::string_view> split(std::string_view record);
```

- The views point into the record. Nothing is copied.
- There is always one field more than there are commas, so an empty record has one empty field.

They also run your program. It reads one line, the record, and prints its fields in brackets with one blank between two of them:

```console
$ echo 'a,,b,' | ./fields
[a] [] [b] []
```

Explaining when a view dangles is for you.
