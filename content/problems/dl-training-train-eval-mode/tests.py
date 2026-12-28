import pytest

from _load import load_solution

_module = load_solution(__file__)
TrainableModule, evaluating = _module.TrainableModule, _module.evaluating


def tree():
    """model with two children, the first of which has a child
    with a child of its own."""
    model, first, second, inner, deep = modules = [TrainableModule() for _ in range(5)]
    model.register_module("first", first)
    model.register_module("second", second)
    first.register_module("inner", inner)
    inner.register_module("deep", deep)
    return modules


def modes(modules):
    return [m.training for m in modules]


def test_a_new_module_is_in_training_mode():
    assert TrainableModule().training is True


def test_eval_reaches_every_depth():
    modules = tree()
    modules[0].eval()
    assert modes(modules) == [False] * 5


def test_train_switches_everything_back():
    modules = tree()
    modules[0].eval()
    modules[0].train()
    assert modes(modules) == [True] * 5
    modules[0].train(False)
    assert modes(modules) == [False] * 5


def test_only_what_lies_below_is_switched():
    modules = tree()
    modules[1].eval()  # the first child, with two modules below it
    assert modes(modules) == [True, False, True, False, False]


def test_both_return_the_module_itself():
    model = tree()[0]
    assert model.eval() is model
    assert model.train() is model


def test_inside_the_block_everything_is_in_evaluation_mode():
    modules = tree()
    with evaluating(modules[0]) as model:
        assert model is modules[0]
        assert modes(modules) == [False] * 5
    assert modes(modules) == [True] * 5


def test_a_frozen_part_stays_frozen():
    modules = tree()
    modules[3].eval()  # inner and deep
    with evaluating(modules[0]):
        pass
    assert modes(modules) == [True, True, True, False, False]


def test_each_module_gets_its_own_mode_back():
    modules = tree()
    before = [False, True, True, False, True]
    for module, mode in zip(modules, before):
        module.training = mode
    with evaluating(modules[0]):
        assert modes(modules) == [False] * 5
    assert modes(modules) == before


def test_an_error_inside_restores_the_modes_and_goes_on():
    modules = tree()
    with pytest.raises(KeyError):
        with evaluating(modules[0]):
            raise KeyError("a wrong batch")
    assert modes(modules) == [True] * 5


def test_blocks_can_be_nested():
    modules = tree()
    with evaluating(modules[0]):
        with evaluating(modules[1]):
            pass
        assert modes(modules) == [False] * 5
    assert modes(modules) == [True] * 5
