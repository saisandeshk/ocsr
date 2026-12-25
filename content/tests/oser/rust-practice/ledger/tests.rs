use super::*;
use super::LedgerError::{Invalid, Overflow};

tests! {
    fn the_amounts_are_added() {
        check_eq!(total("12\n-5\n3"), Ok(10));
        check_eq!(total("7\n"), Ok(7));
    }
    fn a_text_without_amounts_adds_up_to_zero() {
        check_eq!(total(""), Ok(0));
        check_eq!(total("\n\n"), Ok(0));
    }
    fn blank_lines_are_skipped() {
        check_eq!(total("\n12\n\n   \n3\n"), Ok(15));
    }
    fn blanks_around_an_amount_do_not_matter() {
        check_eq!(total("  12 \n\t-5\r\n"), Ok(7));
    }
    fn an_invalid_amount_is_reported_with_its_line() {
        check_eq!(total("12\noops"), Err(Invalid(2)));
        check_eq!(total("oops\n12"), Err(Invalid(1)));
        check_eq!(total("1\n2 3\n"), Err(Invalid(2)));
        check_eq!(total("1.5"), Err(Invalid(1)));
    }
    fn blank_lines_have_a_number_too() {
        check_eq!(total("12\n\n\noops\n"), Err(Invalid(4)));
    }
    fn the_first_invalid_line_is_the_one_reported() {
        check_eq!(total("1\nred\nblue\n"), Err(Invalid(2)));
    }
    fn the_smallest_and_the_largest_amount_are_fine() {
        check_eq!(total("2147483647"), Ok(i32::MAX));
        check_eq!(total("-2147483648"), Ok(i32::MIN));
        check_eq!(total("2147483647\n-2147483648"), Ok(-1));
    }
    fn an_amount_that_is_too_large_is_invalid() {
        check_eq!(total("1\n2147483648"), Err(Invalid(2)));
        check_eq!(total("-99999999999999999999"), Err(Invalid(1)));
    }
    fn a_total_that_is_too_large_is_an_overflow() {
        check_eq!(total("2147483647\n1"), Err(Overflow(2)));
        check_eq!(total("-2147483648\n\n-1"), Err(Overflow(3)));
    }
    fn a_total_that_would_come_back_into_range_has_still_overflowed() {
        check_eq!(total("2147483647\n1\n-1"), Err(Overflow(2)));
    }
    fn whichever_goes_wrong_first_is_reported() {
        check_eq!(total("2147483647\n1\noops"), Err(Overflow(2)));
        check_eq!(total("2147483647\noops\n1"), Err(Invalid(2)));
    }
}
