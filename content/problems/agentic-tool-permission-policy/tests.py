from _load import load_solution

decide = load_solution(__file__).decide

RULES = [
    ("allow", "ls *"),
    ("allow", "git status"),
    ("allow", "git log *"),
    ("ask", "git log --all *"),
    ("deny", "sudo *"),
    ("allow", "sudo -v"),
]


def test_a_star_stands_for_any_number_of_words():
    assert decide("ls", RULES) == "allow" and decide("ls -l  /tmp", RULES) == "allow"


def test_without_a_star_the_words_must_be_the_same():
    assert decide("git  status", RULES) == "allow"
    assert decide("git status -s", RULES) == "ask" and decide("git", RULES) == "ask"


def test_whole_words_are_compared():
    assert (
        decide("lsof", RULES) == "ask"
        and decide("git logs", RULES) == "ask"
        and decide("LS", RULES) == "ask"
    )


def test_the_strictest_rule_counts_in_any_order():
    for rules in (RULES, RULES[::-1]):
        assert (
            decide("git log --all", rules) == "ask"
            and decide("sudo -v", rules) == "deny"
        )


def test_what_nobody_has_named_is_asked_about():
    assert decide("make", RULES) == "ask" and decide("ls", []) == "ask"


def test_each_part_of_a_line_is_checked():
    assert decide("ls | git log; git status", RULES) == "allow"
    assert (
        decide("ls && make", RULES) == "ask"
        and decide("ls || sudo reboot", RULES) == "deny"
    )
    assert (
        decide("ls\nsudo reboot", RULES) == "deny"
        and decide("ls & make", RULES) == "ask"
    )


def test_the_strictest_part_decides_wherever_it_stands():
    assert (
        decide("sudo reboot; ls; make", RULES) == "deny"
        and decide("make; ls", RULES) == "ask"
    )


def test_empty_parts_do_not_count():
    assert decide("ls;", RULES) == "allow" and decide(" ; ls ;; ", RULES) == "allow"
    assert decide("", RULES) == "ask" and decide(" ; ", RULES) == "ask"


def test_hidden_commands_and_written_files_are_asked_about():
    for line in (
        "ls $(make)",
        "ls `make`",
        "ls > files.txt",
        "ls <(make)",
        "git log >>x",
    ):
        assert decide(line, RULES) == "ask", line
    # Without the bracket it is a variable, and nothing else runs.
    assert decide("ls $HOME", RULES) == "allow"


def test_a_denied_line_stays_denied():
    assert decide("sudo ls > files.txt", RULES) == "deny"


def test_a_star_alone_matches_everything():
    assert decide("make all", [("allow", "*")]) == "allow"
    assert decide("make all", [("allow", "*"), ("deny", "make *")]) == "deny"
