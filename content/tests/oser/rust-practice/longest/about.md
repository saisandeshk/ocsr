The tests call this function:

```rust
fn longest(text: &str) -> Option<&str>
```

- Words are separated by any amount of white space: blanks, tabs and line breaks.
- The length of a word is its number of `char`s.
- The word that comes back is a part of the text itself.

They also run your program. It reads its whole standard input and prints the longest word on a line of its own. When there are no words it prints nothing.

```console
$ echo 'red gold blue' | ./longest
gold
```
