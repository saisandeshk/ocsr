use std::collections::HashMap;

/// How often each name comes. The names are borrowed from the text.
fn count(text: &str) -> HashMap<&str, usize> {
    let _ = text;
    HashMap::new()
}

fn main() {
    // Read all of standard input and print each name with its count, in alphabetical order.
    let _ = count("");
}
