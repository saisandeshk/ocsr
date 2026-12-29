import pytest

from _load import load_solution

mod = load_solution(__file__)
Module, Binder, search_order = mod.Module, mod.Binder, mod.search_order


def modules():
    return {
        "app": Module({"main", "log"}, {"draw", "log"}, ["libui.so", "libm.so"]),
        "libui.so": Module(
            {"draw", "log"}, {"log", "alloc", "sin"}, ["libc.so", "libx.so"]
        ),
        "libm.so": Module({"sin"}, {"alloc"}, ["libc.so"]),
        "libc.so": Module({"alloc", "free"}, set(), []),
        "libx.so": Module({"alloc", "open"}, {"free"}, ["libc.so", "libui.so"]),
        "spy.so": Module({"alloc"}, {"free"}, ["libspy.so"]),
        "libspy.so": Module({"free", "note"}, {"open"}, []),
    }


def test_the_order_is_breadth_first_and_names_each_file_once():
    order = search_order(modules(), "app")
    assert order == ["app", "libui.so", "libm.so", "libc.so", "libx.so"]


def test_preloaded_files_come_behind_the_program_and_their_needs_later():
    order = search_order(modules(), "app", ["spy.so", "libm.so"])
    assert order == [
        "app", "spy.so", "libm.so", "libui.so", "libspy.so", "libc.so", "libx.so"
    ]  # fmt: skip


def test_the_first_definition_in_the_order_is_called():
    binder = Binder(modules(), "app")
    assert binder.call("app", "draw") == "libui.so"
    assert binder.call("libm.so", "alloc") == "libc.so"
    assert binder.call("libx.so", "open") == "libx.so"


def test_a_library_can_lose_its_own_function_to_the_program():
    binder = Binder(modules(), "app")
    assert binder.call("libui.so", "log") == "app"
    assert binder.searched == 1


def test_a_second_call_does_not_search_again():
    binder = Binder(modules(), "app")
    assert binder.searched == 0
    assert {binder.call("libui.so", "alloc") for _ in range(50)} == {"libc.so"}
    assert binder.searched == 4


def test_each_module_has_a_table_of_its_own():
    binder = Binder(modules(), "app")
    binder.call("libui.so", "alloc")
    binder.call("libm.so", "alloc")
    binder.call("libm.so", "alloc")
    assert binder.searched == 8


def test_a_preloaded_wrapper_gets_the_calls_and_finds_the_real_one():
    binder = Binder(modules(), "app", ["spy.so"])
    assert binder.call("libui.so", "alloc") == "spy.so"
    assert binder.searched == 2
    assert binder.after("spy.so", "alloc") == "libc.so"
    assert binder.searched == 2 + 4
    binder.after("spy.so", "alloc")
    assert binder.searched == 2 + 4 + 4
    assert binder.after("libc.so", "alloc") == "libx.so"


def test_a_missing_function_shows_up_at_the_call():
    files = modules()
    files["libm.so"].uses.add("cos")
    binder = Binder(files, "app")
    assert binder.call("app", "draw") == "libui.so"
    for looks in (2 + 5, 2 + 5 + 5):
        with pytest.raises(LookupError):
            binder.call("libm.so", "cos")
        assert binder.searched == looks
    with pytest.raises(LookupError):
        binder.after("libx.so", "open")


def test_binding_at_the_start_searches_for_every_use():
    binder = Binder(modules(), "app", now=True)
    looks = 2 + 1 + (1 + 4 + 3) + 4 + 4
    assert binder.searched == looks
    assert binder.call("libui.so", "sin") == "libm.so"
    assert binder.call("app", "draw") == "libui.so"
    assert binder.searched == looks
    assert binder.call("app", "open") == "libx.so"
    assert binder.searched == looks + 5


def test_binding_at_the_start_finds_what_is_missing():
    files = modules()
    files["libm.so"].uses.add("cos")
    with pytest.raises(LookupError):
        Binder(files, "app", now=True)
    files["unused.so"] = Module(set(), {"nothing"}, [])
    files["libm.so"].uses.remove("cos")
    assert Binder(files, "app", now=True).call("libm.so", "alloc") == "libc.so"
