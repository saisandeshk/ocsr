use std::io::{self, Read};

/// The first of the longest words, borrowed from the text.
fn longest(text: &str) -> Option<&str> {
    let mut best: Option<(&str, usize)> = None;
    for word in text.split_whitespace() {
        let length = word.chars().count();
        if best.is_none_or(|(_, longest)| length > longest) {
            best = Some((word, length));
        }
    }
    best.map(|(word, _)| word)
}

fn main() -> io::Result<()> {
    let mut text = String::new();
    io::stdin().read_to_string(&mut text)?;
    if let Some(word) = longest(&text) {
        println!("{word}");
    }
    Ok(())
}
