The tests use this type and call this function:

```rust
#[derive(Debug, PartialEq)]
enum LedgerError {
    Invalid(usize),  // the line with something that is not an i32
    Overflow(usize), // the line whose amount took the total out of range
}

fn total(text: &str) -> Result<i32, LedgerError>
```

- Lines are numbered from 1. Blank lines are skipped, but they have a number too. A line with only blanks is a blank line.
- Blanks before and after an amount do not matter.
- An amount that is itself too large for an `i32` is invalid.
- The total overflows on the first line where the sum so far leaves the range of an `i32`, whatever comes after it.
- A text without amounts has the total 0.

They also run your program. It reads the ledger from its standard input and prints the total. When that fails it prints nothing there, but one of these two lines on standard error, and ends with status 1:

```
error on line 2
overflow on line 3
```
