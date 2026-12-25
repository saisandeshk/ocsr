use std::io::{self, Read};
use std::process::ExitCode;

#[derive(Debug, PartialEq)]
enum LedgerError {
    Invalid(usize),
    Overflow(usize),
}

/// The sum of the amounts, one on each line. The first thing that goes wrong ends it.
fn total(text: &str) -> Result<i32, LedgerError> {
    let mut sum = 0i64;
    let mut last = 0;
    for (index, line) in text.lines().enumerate() {
        let line = line.trim();
        if line.is_empty() {
            continue;
        }
        let amount: i32 = line.parse().map_err(|_| LedgerError::Invalid(index + 1))?;
        sum += i64::from(amount);
        last = index + 1;
    }
    i32::try_from(sum).map_err(|_| LedgerError::Overflow(last))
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
