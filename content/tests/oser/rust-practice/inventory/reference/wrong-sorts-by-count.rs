use std::collections::HashMap;
use std::io::{self, Read};

/// How often each name comes. The names are borrowed from the text.
fn count(text: &str) -> HashMap<&str, usize> {
    let mut counts = HashMap::new();
    for name in text.split_whitespace() {
        *counts.entry(name).or_insert(0) += 1;
    }
    counts
}

fn main() -> io::Result<()> {
    let mut text = String::new();
    io::stdin().read_to_string(&mut text)?;
    // A map has no order of its own. The names are put in one here.
    let mut items: Vec<_> = count(&text).into_iter().collect();
    items.sort_by_key(|&(name, number)| (std::cmp::Reverse(number), name));
    for (name, number) in items {
        println!("{name} {number}");
    }
    Ok(())
}
