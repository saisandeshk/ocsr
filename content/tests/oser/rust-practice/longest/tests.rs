use super::*;

tests! {
    fn the_longest_word_is_found() {
        check_eq!(longest("a green fox"), Some("green"));
        check_eq!(longest("fox a green"), Some("green"));
        check_eq!(longest("green a fox"), Some("green"));
    }
    fn a_single_word_is_the_longest() {
        check_eq!(longest("fox"), Some("fox"));
    }
    fn of_two_equally_long_words_the_first_one_counts() {
        check_eq!(longest("red gold blue"), Some("gold"));
        check_eq!(longest("one two six"), Some("one"));
    }
    fn an_empty_text_has_no_words() {
        check_eq!(longest(""), None);
    }
    fn a_text_of_blanks_has_no_words() {
        check_eq!(longest("   "), None);
        check_eq!(longest(" \t\n"), None);
    }
    fn any_white_space_separates_words() {
        check_eq!(longest("  red   gold  "), Some("gold"));
        check_eq!(longest("red\tgold\nblue\r\nsilver\n"), Some("silver"));
    }
    fn characters_are_counted_and_not_bytes() {
        check_eq!(longest("éé abc"), Some("abc")); // two characters in four bytes
        check_eq!(longest("abc äöü"), Some("abc"));
        check_eq!(longest("abc äöüß"), Some("äöüß"));
    }
    fn the_word_is_borrowed_from_the_text() {
        let text = String::from("red gold blue");
        let word = longest(&text).unwrap_or_default();
        check_eq!(word.as_ptr() as usize - text.as_ptr() as usize, 4);
    }
    fn the_word_outlives_everything_but_the_text() {
        let text = String::from("red gold");
        let word = { let part = text.as_str(); longest(part) };
        check_eq!(word, Some("gold"));
    }
}
