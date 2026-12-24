The tests use this class. What it keeps in private is up to you.

```cpp
class text_buffer {
public:
    void append(std::string_view text);
    bool undo();               /* false when there is nothing to undo */
    std::string text() const;  /* all of the text as it is now */
};
```

- A new buffer is empty and has no history.
- Every append is one edit, however long the text is, also when it is empty. Any number of edits can be undone, the last one first.
- A copy has the text and the history of the original. From then on the two know nothing of each other.
- `text` may also return a `const std::string &`, and all of them may be `noexcept`.

They also run your program. It appends `red`, prints the text, appends ` fox`, prints it, undoes that and prints it again:

```
red
red fox
red
```
