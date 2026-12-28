import numpy as np
import pytest

from _load import load_solution

_module = load_solution(__file__)
make_tensor_record, add_records = _module.make_tensor_record, _module.add_records
detach_record, to_device_record = _module.detach_record, _module.to_device_record


def test_a_record_holds_what_it_was_given():
    data = np.array([1.0, 2.0])
    rec = make_tensor_record(data, device="cuda:0", requires_grad=True)
    assert set(rec) == {"data", "device", "requires_grad"}
    assert rec["data"] is data
    assert (rec["device"], rec["requires_grad"]) == ("cuda:0", True)


def test_a_plain_record_is_on_the_cpu_and_needs_no_gradient():
    rec = make_tensor_record(np.zeros(2))
    assert (rec["device"], rec["requires_grad"]) == ("cpu", False)


def test_a_sum_broadcasts():
    a = make_tensor_record(np.array([[1.0, 2.0], [3.0, 4.0]]))
    b = make_tensor_record(np.array([10.0, 20.0]))
    assert np.array_equal(add_records(a, b)["data"], [[11, 22], [13, 24]])


@pytest.mark.parametrize(
    "a, b, want",
    [
        (True, False, True),
        (False, True, True),
        (True, True, True),
        (False, False, False),
    ],
)
def test_a_sum_needs_a_gradient_if_one_input_does(a, b, want):
    left, right = (make_tensor_record(np.zeros(2), requires_grad=x) for x in (a, b))
    assert add_records(left, right)["requires_grad"] is want


def test_a_sum_stays_on_the_device_of_both():
    a = make_tensor_record(np.zeros(2), device="cuda:0")
    assert add_records(a, a)["device"] == "cuda:0"


def test_two_devices_cannot_be_added():
    with pytest.raises(ValueError):
        add_records(
            make_tensor_record(np.zeros(2)),
            make_tensor_record(np.zeros(2), device="cuda:0"),
        )


def test_the_mark_goes_through_a_chain_until_it_is_detached():
    weight = make_tensor_record(np.ones(2), requires_grad=True)
    one = make_tensor_record(np.ones(2))
    far = add_records(add_records(weight, one), one)
    assert far["requires_grad"] is True
    assert add_records(detach_record(far), one)["requires_grad"] is False


def test_detaching_shares_the_numbers():
    rec = make_tensor_record(np.array([1.0, 2.0]), device="cuda:0", requires_grad=True)
    detached = detach_record(rec)
    detached["data"][0] = 9.0
    assert rec["data"][0] == 9.0
    assert (detached["device"], detached["requires_grad"]) == ("cuda:0", False)


def test_moving_copies_the_numbers():
    rec = make_tensor_record(np.array([1.0, 2.0]), requires_grad=True)
    moved = to_device_record(rec, "cuda:0")
    assert np.array_equal(moved["data"], [1.0, 2.0])
    moved["data"][0] = 9.0
    assert rec["data"][0] == 1.0
    assert (moved["device"], moved["requires_grad"]) == ("cuda:0", True)


def test_a_record_that_is_there_already_is_returned_itself():
    rec = make_tensor_record(np.zeros(2), device="cuda:0")
    assert to_device_record(rec, "cuda:0") is rec


def test_no_record_is_changed():
    rec = make_tensor_record(np.array([1.0, 2.0]), requires_grad=True)
    other = make_tensor_record(np.array([3.0, 4.0]))
    detach_record(rec)
    to_device_record(rec, "cuda:0")
    add_records(rec, other)
    add_records(other, rec)
    assert (rec["device"], rec["requires_grad"], other["requires_grad"]) == (
        "cpu",
        True,
        False,
    )
    assert np.array_equal(rec["data"], [1.0, 2.0])
    assert np.array_equal(other["data"], [3.0, 4.0])
