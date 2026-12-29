import random

import pytest

from _load import load_solution

mod = load_solution(__file__)
write, read = mod.write, mod.read


def pointer(kind):
    return ("pointer", kind)


def array(n, kind):
    return ("array", n, kind)


def function(takes, gives):
    return ("function", takes, gives)


HANDLER = pointer(function(["int"], "void"))

# Declarations, and what the lessons of any C course say about them.
KNOWN = [
    ("int x", "x", "int"),
    ("char *s", "s", pointer("char")),
    ("int *p[3]", "p", array(3, pointer("int"))),
    ("int (*q)[3]", "q", pointer(array(3, "int"))),
    ("int *f(void)", "f", function([], pointer("int"))),
    ("int (*fp)(int)", "fp", pointer(function(["int"], "int"))),
    ("int (*fp[4])(int)", "fp", array(4, pointer(function(["int"], "int")))),
    ("const char *names[5]", "names", array(5, pointer("const char"))),
    ("char **argv", "argv", pointer(pointer("char"))),
    ("unsigned long grid[2][7]", "grid", array(2, array(7, "unsigned long"))),
    (
        "void (*signal(int, void (*)(int)))(int)",
        "signal",
        function(["int", HANDLER], HANDLER),
    ),
]


def random_kind(rng, depth, outer=""):
    """Any type that C allows: no function gives an array or a function."""
    if depth == 0 or rng.random() < 0.15:
        return rng.choice(["int", "char", "const char", "unsigned long", "double"])
    choices = ["pointer"]
    if outer != "function":
        choices.append("array")
    if outer in ("", "pointer"):
        choices.append("function")
    match rng.choice(choices):
        case "pointer":
            return pointer(random_kind(rng, depth - 1, "pointer"))
        case "array":
            return array(rng.randint(1, 99), random_kind(rng, depth - 1, "array"))
    takes = [pointer(random_kind(rng, 2, "pointer")) for _ in range(rng.randint(0, 2))]
    return function(takes, random_kind(rng, depth - 1, "function"))


@pytest.mark.parametrize("text, name, kind", KNOWN)
def test_a_known_declaration_is_written(text, name, kind):
    assert write(name, kind) == text


@pytest.mark.parametrize("text, name, kind", KNOWN)
def test_a_known_declaration_is_read(text, name, kind):
    assert read(text) == (name, kind)


def test_a_type_without_a_name():
    assert write("", "int") == "int" and read("int") == ("", "int")
    assert write("", pointer("char")) == "char *" and read("char *") == (
        "",
        pointer("char"),
    )
    assert write("", HANDLER) == "void (*)(int)" and read("void(*)(int)")[1] == HANDLER
    assert read("int [3]") == ("", array(3, "int"))


def test_names_of_parameters_are_left_out():
    name, kind = read("int main(int argc, char **argv)")
    assert (name, kind) == ("main", function(["int", pointer(pointer("char"))], "int"))
    text = "void sort(void *base, long n, int (*less)(const void *a, const void *b))"
    less = pointer(function([pointer("const void")] * 2, "int"))
    assert read(text)[1] == function([pointer("void"), "long", less], "void")


def test_blanks_and_brackets_make_no_difference():
    assert read("  int*p [ 3 ] ") == read("int *p[3]") == read("int (*(p[3]))")
    assert read("unsigned   long\tx") == ("x", "unsigned long")
    assert read("int ((x))") == ("x", "int")


def test_a_function_that_returns_a_pointer_to_an_array():
    kind = function([], pointer(array(3, array(4, "int"))))
    assert write("rows", kind) == "int (*rows(void))[3][4]"
    assert read("int (*rows(void))[3][4]") == ("rows", kind)


def test_every_random_type_comes_back():
    rng = random.Random(0)
    for _ in range(500):
        kind = random_kind(rng, 5)
        text = write("x", kind)
        assert read(text) == ("x", kind), text
        assert read(write("", kind)) == ("", kind), text
