import copy

from _load import load_solution

mod = load_solution(__file__)
arguments, expand = mod.arguments, mod.expand

MAX = (["a", "b"], "((a) > (b) ? (a) : (b))")
SQUARE = (["x"], "x * x")


def same(got, want):
    """Whether two texts have the same tokens. All blanks are left out."""
    return got.replace(" ", "") == want.replace(" ", "")


def test_arguments_are_cut_at_the_outer_commas():
    call = list("(a,b+c);")
    assert arguments(call) == ([["a"], ["b", "+", "c"]], [";"])
    assert arguments(list("(f(x,y),(z))+1")) == (
        [list("f(x,y)"), list("(z)")],
        ["+", "1"],
    )


def test_a_call_with_one_or_no_argument():
    assert arguments(["(", "42", ")"]) == ([["42"]], [])
    assert arguments(["(", ")", "(", ")"]) == ([[]], ["(", ")"])


def test_a_name_is_replaced_and_a_part_of_a_name_is_not():
    macros = {"N": "10"}
    assert expand("int N1 = N; aN = N*N;", macros) == "int N1 = 10 ; aN = 10 * 10 ;"
    assert expand('puts("N");', macros) == 'puts ( "N" ) ;'
    # A macro with nothing in it is replaced by nothing.
    assert expand("API int f;", {"API": ""}) == "int f ;"


def test_the_argument_goes_in_as_text():
    assert expand("SQUARE(a + 1)", {"SQUARE": SQUARE}) == "a + 1 * a + 1"
    want = "((i++) > (j) ? (i++) : (j))"
    assert same(expand("MAX(i++, j)", {"MAX": MAX}), want)


def test_parameters_are_replaced_at_the_same_time():
    macros = {"SWAP": (["a", "b"], "b a")}
    assert expand("SWAP(b, a)", macros) == "a b"
    assert expand("SWAP(f(1, 2), 3)", macros) == "3 f ( 1 , 2 )"


def test_a_result_is_searched_again():
    macros = {"A": "B + 1", "B": "C", "C": "7", "TWO": "SQUARE(2)", "SQUARE": SQUARE}
    assert expand("A", macros) == "7 + 1" and expand("TWO", macros) == "2 * 2"
    # The name of the macro comes in as an argument.
    macros["CALL"] = (["f", "x"], "f(x)")
    assert expand("CALL(SQUARE, B)", macros) == "7 * 7"


def test_a_macro_is_not_replaced_in_its_own_result():
    assert expand("n = n;", {"n": "(n + 1)"}) == "( n + 1 ) = ( n + 1 ) ;"
    assert expand("a b", {"a": "b x", "b": "a y"}) == "a y x b x y"


def test_a_macro_inside_of_its_own_argument():
    got = expand("MAX(MAX(p, q), r)", {"MAX": MAX})
    inner = "((p)>(q)?(p):(q))"
    assert same(got, f"(({inner})>(r)?({inner}):(r))")


def test_a_refused_name_stays_refused():
    macros = {"n": "(n + 1)", "ID": (["x"], "x"), "TWICE": (["x"], "ID(x) ID(x)")}
    assert expand("ID(n)", macros) == "( n + 1 )"
    assert expand("TWICE(ID(n))", macros) == "( n + 1 ) ( n + 1 )"


def test_a_name_without_brackets_is_left_alone():
    macros = {"MAX": MAX, "F": (["x"], "[x]")}
    assert expand("int (*p) = MAX; F() F", macros) == "int ( * p ) = MAX ; [ ] F"


def test_an_expansion_that_gcc_gives_too():
    macros = {
        "MIN": (["a", "b"], "((a) < (b) ? (a) : (b))"),
        "WIDTH": "(COLS - 2 * PAD)",
        "COLS": "MIN(cols, 80)",
        "PAD": "2",
    }
    before = copy.deepcopy(macros)
    want = "for (i=0; i < ((n) < ((((cols) < (80) ? (cols) : (80)) - 2 * 2)) ? (n) "
    want += ": ((((cols) < (80) ? (cols) : (80)) - 2 * 2))); i++)"
    assert same(expand("for (i = 0; i < MIN(n, WIDTH); i++)", macros), want)
    assert macros == before
