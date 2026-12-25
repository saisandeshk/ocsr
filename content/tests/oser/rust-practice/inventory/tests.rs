use super::*;

/// The counts in a fixed order, so that they can be compared.
fn sorted(text: &str) -> Vec<(&str, usize)> {
    let mut all: Vec<_> = count(text).into_iter().collect();
    all.sort();
    all
}

tests! {
    fn every_name_is_counted() {
        check_eq!(sorted("pear apple pear"), [("apple", 1), ("pear", 2)]);
    }
    fn a_text_without_names_counts_nothing() {
        check_eq!(sorted(""), []);
        check_eq!(sorted(" \n\t "), []);
    }
    fn any_white_space_separates_names() {
        check_eq!(sorted("  pear\tfig\n\npear  "), [("fig", 1), ("pear", 2)]);
    }
    fn capital_letters_make_another_name() {
        check_eq!(sorted("Fig fig Fig"), [("Fig", 2), ("fig", 1)]);
    }
    fn the_order_of_the_items_does_not_matter() {
        check_eq!(sorted("a b c b a a"), sorted("c a a b a b"));
    }
    fn the_names_are_borrowed_from_the_text() {
        let text = String::from("pear fig pear");
        let start = text.as_ptr() as usize;
        for name in count(&text).keys() {
            check!((start..start + text.len()).contains(&(name.as_ptr() as usize)));
        }
        check_eq!(count(&text).len(), 2);
    }
}
