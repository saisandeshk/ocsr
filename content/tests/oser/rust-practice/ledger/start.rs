#[derive(Debug, PartialEq)]
enum LedgerError {
    Invalid(usize),  // the line with something that is not an i32
    Overflow(usize), // the line whose amount took the total out of range
}

/// The sum of the amounts, one on each line.
fn total(text: &str) -> Result<i32, LedgerError> {
    let _ = text;
    Err(LedgerError::Overflow(0))
}

fn main() {
    // Read the ledger from standard input and print its total, or what is wrong and on which line.
    if total("") == Err(LedgerError::Invalid(0)) {}
}
