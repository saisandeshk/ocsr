import pytest
from _load import load_solution

temporarily = load_solution(__file__).temporarily


class Model:
    dropout = 0.1

    def __init__(self):
        self.training = True


def test_the_new_values_hold_in_the_block_only():
    model = Model()
    with temporarily(model, training=False):
        assert model.training is False
    assert model.training is True


def test_as_gives_the_object():
    model = Model()
    with temporarily(model, training=False) as inside:
        assert inside is model


def test_after_an_error_all_is_as_it_was_and_the_error_comes_out():
    model = Model()
    with pytest.raises(ValueError, match="wrong"):
        with temporarily(model, training=False, dropout=0.9):
            raise ValueError("wrong")
    assert model.training is True and model.dropout == 0.1


def test_what_did_not_exist_is_gone_again():
    model = Model()
    with temporarily(model, note="test"):
        assert model.note == "test"
    assert not hasattr(model, "note")


def test_what_came_from_the_class_comes_from_there_again():
    model = Model()
    with temporarily(model, dropout=0.0):
        assert model.dropout == 0.0 and Model.dropout == 0.1
    assert "dropout" not in vars(model)


def test_two_blocks_in_each_other():
    model = Model()
    with temporarily(model, dropout=0.2):
        with temporarily(model, dropout=0.3):
            assert model.dropout == 0.3
        assert model.dropout == 0.2
    assert model.dropout == 0.1


def test_a_change_inside_of_the_block_is_undone_too():
    model = Model()
    with temporarily(model, training=False, note=1):
        model.training = "maybe"
        del model.note
    assert model.training is True and not hasattr(model, "note")


def test_other_attributes_are_not_touched():
    model = Model()
    with temporarily(model, training=False):
        model.steps = 5
    assert model.steps == 5


def test_leaving_with_a_return():
    model = Model()

    def f():
        with temporarily(model, training=False):
            return model.training

    assert f() is False and model.training is True


def test_a_change_that_fails_undoes_those_before_it():
    class Fixed(Model):
        @property
        def size(self):
            return 3

    model = Fixed()
    with pytest.raises(AttributeError):
        with temporarily(model, training=False, size=5):
            raise AssertionError("the block must not run")
    assert model.training is True and model.size == 3


def test_none_is_a_value_like_any_other():
    model = Model()
    model.note = None
    with temporarily(model, note=1):
        pass
    assert model.note is None
