import copy
import random

from _load import load_solution

mod = load_solution(__file__)
make_index, find = mod.make_index, mod.find

RECIPES = {
    "risotto": ["rice", "wine", "cheese"],
    "curry": ["rice", "tomato", "nuts"],
    "paella": ["rice", "tomato", "wine"],
    "soup": ["tomato", "onion", "tomato"],
}


def test_each_ingredient_knows_its_recipes():
    index = make_index(RECIPES)
    assert index["rice"] == {"risotto", "curry", "paella"} and index["onion"] == {
        "soup"
    }
    assert (
        set(index) == {"rice", "wine", "cheese", "tomato", "nuts", "onion"}
        and make_index({}) == {}
    )


def test_everything_that_is_wanted_is_there():
    index = make_index(RECIPES)
    assert find(index, ["rice"], []) == {"risotto", "curry", "paella"}
    assert find(index, ["rice", "tomato"], []) == {"curry", "paella"}


def test_nothing_that_is_unwanted_is_there():
    assert find(make_index(RECIPES), ["tomato"], ["nuts", "wine"]) == {"soup"}


def test_without_a_wish_everything_fits():
    index = make_index(RECIPES)
    assert (
        find(index, [], []) == set(RECIPES)
        and find(index, [], ["rice"]) == {"soup"}
        and find({}, [], []) == set()
    )


def test_an_ingredient_that_nobody_has():
    index = make_index(RECIPES)
    assert find(index, ["rice", "gold"], []) == set() and find(
        index, ["wine"], ["gold"]
    ) == {"risotto", "paella"}
    assert "gold" not in index


def test_the_index_is_the_same_after_many_questions():
    index = make_index(RECIPES)
    before = copy.deepcopy(index)
    for wanted, without in (
        (["rice", "tomato"], ["nuts"]),
        (["tomato"], ["rice"]),
        ([], ["wine"]),
    ):
        find(index, wanted, without)
    assert index == before


def test_the_answer_belongs_to_the_caller():
    index = make_index(RECIPES)
    for wanted in (["rice"], []):
        find(index, wanted, []).add("cake")
    assert index["rice"] == {"risotto", "curry", "paella"} and "cake" not in find(
        index, [], []
    )


def test_random_questions_agree_with_reading_everything():
    rng = random.Random(0)
    recipes = {
        f"r{i}": rng.choices("abcdefgh", k=rng.randrange(1, 7)) for i in range(80)
    }
    index = make_index(recipes)
    for _ in range(100):
        wanted, without = (
            rng.sample("abcdefgh", rng.randrange(3)),
            rng.sample("abcdefgh", rng.randrange(3)),
        )
        want = {
            n
            for n, r in recipes.items()
            if set(wanted) <= set(r) and not set(without) & set(r)
        }
        assert find(index, wanted, without) == want
