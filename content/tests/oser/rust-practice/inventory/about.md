The tests call this function:

```rust
/// How often each name comes. The names are borrowed from the text.
fn count(text: &str) -> HashMap<&str, usize>
```

They also run your program. It reads its whole standard input and prints each name with its count, one to a line, with one blank between them:

```console
$ echo 'pear apple pear' | ./inventory
apple 1
pear 2
```

- Alphabetical order is the order in which Rust compares strings: capital letters come before small ones.
- Names are separated by any amount of white space.
- An input without names prints nothing.
