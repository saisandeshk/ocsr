use std::io::{self, Read};
use std::process::ExitCode;

#[derive(Debug, PartialEq)]
enum LedgerError {
    Invalid(usize),
    Overflow(usize),
}

/// The sum of the amounts, one on each line. The first thing that goes wrong ends it.
fn total(text: &str) -> Result<i32, LedgerError> {
    let mut sum = 0i32;
    for (index, line) in text.lines().enumerate() {
        let line = line.trim();
        if line.is_empty() {
            continue;
        }
        let amount: i32 = line.parse().map_err(|_| LedgerError::Invalid(index + 1))?;
        sum = sum.checked_add(amount).ok_or(LedgerError::Overflow(index + 1))?;
    }
    Ok(sum)
}

fn main() -> ExitCode {
    let mut text = String::new();
    if let Err(error) = io::stdin().read_to_string(&mut text) {
        eprintln!("cannot read the ledger: {error}");
        return ExitCode::FAILURE;
    }
    match total(&text) {
        Ok(sum) => {
            println!("{sum}");
            return ExitCode::SUCCESS;
        }
        Err(LedgerError::Invalid(line)) => eprintln!("error on line {line}"),
        Err(LedgerError::Overflow(line)) => eprintln!("overflow on line {line}"),
    }
    ExitCode::FAILURE
}
