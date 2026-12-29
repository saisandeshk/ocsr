import pytest

from _load import load_solution

mod = load_solution(__file__)
uses, measure, uphill = mod.uses, mod.measure, mod.uphill


def test_all_ways_of_writing_an_import():
    names = ["a.b.one", "a.b.two", "a.c.three", "a.top"]
    sources = dict.fromkeys(names, "")

    def used(source):
        return uses(sources | {"a.b.me": source})["a.b.me"]

    assert used("import a.b.one, a.c.three as t") == {"a.b.one", "a.c.three"}
    assert used("from a.b import one, two") == {"a.b.one", "a.b.two"}
    assert used("from a.c.three import x, y") == {"a.c.three"}
    assert used("from . import one\nfrom .two import z") == {"a.b.one", "a.b.two"}
    assert used("from .. import top\nfrom ..c import three") == {"a.top", "a.c.three"}
    assert used("from ..c.three import x as three") == {"a.c.three"}


def test_only_real_imports_of_known_modules_count():
    sources = {
        "a.x": '"""import a.y"""\n# import a.y\ntext = "from a import y"\nimport os\nimport a.x',
        "a.y": "def late():\n    if True:\n        from a import x\n    return x",
        "a.z": "from a import nothing\nfrom collections.abc import Callable",
    }
    assert uses(sources) == {"a.x": set(), "a.y": {"a.x"}, "a.z": set()}


def test_a_name_that_is_a_module_and_one_that_is_not():
    sources = {"a.b": "", "a.b.c": "", "a.d": "from a.b import c, other"}
    assert uses(sources)["a.d"] == {"a.b.c", "a.b"}
    sources["a.d"] = "from a.b import c"
    assert uses(sources)["a.d"] == {"a.b.c"}


def test_modules_are_counted_and_not_the_single_uses():
    used = {
        "p.a": {"q.x", "q.y", "p.b"},
        "p.b": {"q.x"},
        "q.x": set(),
        "q.y": {"r.z"},
        "r.z": set(),
    }
    assert measure(used) == {
        "p": (0, 2, 1.0),
        "q": (2, 1, pytest.approx(1 / 3)),
        "r": (1, 0, 0.0),
    }
    assert list(measure(used)) == ["p", "q", "r"]


def test_a_part_on_its_own_has_the_number_zero():
    assert measure({"m.a": {"m.b"}, "m.b": set()}) == {"m": (0, 0, 0.0)}
    assert uphill({"m.a": {"m.b"}, "m.b": set()}) == []


def test_downhill_is_fine_and_uphill_is_found():
    used = {
        "app.main": {"core.x", "plug.y"},
        "app.more": {"core.x"},
        "core.x": set(),
        "plug.y": {"core.x"},
    }
    assert uphill(used) == []
    used["core.x"] = {"plug.z"}
    used["plug.z"] = {"far.a", "far.b"}
    used |= {"far.a": set(), "far.b": set()}
    # core has three incoming and one outgoing, plug has two and three.
    assert uphill(used) == [("core", "plug")]


def test_equal_numbers_are_not_uphill():
    assert uphill({"a.x": {"b.y"}, "b.y": {"a.x"}}) == []


def test_a_circle_of_different_numbers_has_a_step_uphill():
    used = {
        "a.x": {"b.x"},
        "b.x": {"c.x"},
        "c.x": {"a.x"},
        "d.x": {"b.x"},
        "d.y": {"b.x"},
    }
    numbers = measure(used)
    assert numbers["b"] == (3, 1, 0.25) and numbers["c"][2] == 0.5
    assert uphill(used) == [("b", "c")]
