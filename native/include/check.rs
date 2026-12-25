// check.rs: tests for Rust, the counterpart of check.h. It and tests.rs become modules at the end of the reader's file,
// so that the tests see what is private.
//
//     use super::*;
//     tests! {
//         fn the_first_of_two_equal_words_counts() { check_eq!(longest("red fox"), Some("red")); }
//     }
//
// Without CHECK_ONLY the program lists its tests in their order. With it, that one runs, right here, for a debugger or a
// recorder to follow. A test that came to its end makes the file CHECK_OUT.

macro_rules! check_eq {
    ($got:expr, $want:expr $(,)?) => {
        match (&$got, &$want) {
            (got, want) => {
                if *got != *want {
                    crate::__check::fail(format!("{}\u{1}{got:?}\u{1}{want:?}", stringify!($got)))
                }
            }
        }
    };
}
macro_rules! check {
    ($condition:expr $(,)?) => {
        if !$condition {
            crate::__check::fail(stringify!($condition).into())
        }
    };
}
macro_rules! tests {
    ($(fn $name:ident() $body:block)*) => {
        $(fn $name() $body)*
        pub fn __run() {
            crate::__check::run(&[$((stringify!($name), $name)),*])
        }
    };
}

/// Ends the test, and tells the desk why if it is listening.
pub fn fail(why: String) -> ! {
    if std::env::var("CHECK_OUT").is_ok() {
        eprintln!("\u{1}{why}\u{1}");
    }
    std::process::exit(77)
}

#[cfg(target_os = "linux")]
unsafe extern "C" {
    fn prctl(option: i32, ...) -> i32;
}

pub fn run(all: &[(&str, fn())]) {
    let Ok(only) = std::env::var("CHECK_ONLY") else {
        return all.iter().for_each(|(name, _)| println!("{name}"));
    };
    let out = std::env::var("CHECK_OUT");
    #[cfg(target_os = "linux")]
    if out.is_ok() {
        unsafe { prctl(4, 0) }; // PR_SET_DUMPABLE: a crash in a test is not one to report to the system
    }
    for (name, test) in all {
        if only == *name {
            test()
        }
    }
    if let Ok(file) = out {
        std::fs::write(file, "").unwrap()
    }
}
