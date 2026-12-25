use std::io::{self, Read};

/// The first of the longest words, borrowed from the text.
fn longest(text: &str) -> Option<&str> {
    text.split_whitespace().max_by_key(|word| word.chars().count())
}

fn main() -> io::Result<()> {
    let mut text = String::new();
    io::stdin().read_to_string(&mut text)?;
    if let Some(word) = longest(&text) {
        println!("{word}");
    }
    Ok(())
}
