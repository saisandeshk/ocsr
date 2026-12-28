import numpy as np
import pytest

from _load import load_solution

_module = load_solution(__file__)
make_tensor_meta = _module.make_tensor_meta
cast_floats_to_tensor_default = _module.cast_floats_to_tensor_default
check_same_device = _module.check_same_device


def test_an_array_is_described():
    meta = make_tensor_meta(np.zeros((32, 784), dtype=np.float32), device="cuda:0")
    assert meta == {"shape": (32, 784), "dtype": "float32", "device": "cuda:0"}


def test_the_device_is_the_cpu_unless_told():
    assert make_tensor_meta(np.arange(3)) == {
        "shape": (3,),
        "dtype": "int64",
        "device": "cpu",
    }


def test_the_type_is_a_string():
    assert type(make_tensor_meta(np.array(True))["dtype"]) is str


def test_float64_becomes_float32():
    got = cast_floats_to_tensor_default(np.array([[1.5, -2.0]]))
    assert got.dtype == np.float32
    assert np.array_equal(got, [[1.5, -2.0]])


@pytest.mark.parametrize(
    "dtype", [np.int64, np.int32, np.bool_, np.float32, np.float16]
)
def test_every_other_type_is_handed_on(dtype):
    arr = np.array([1, 0, 1], dtype=dtype)
    assert cast_floats_to_tensor_default(arr) is arr


def test_the_float64_array_stays_as_it_was():
    arr = np.array([1.5, 2.5])
    cast_floats_to_tensor_default(arr)[0] = 9.0
    assert arr.dtype == np.float64
    assert np.array_equal(arr, [1.5, 2.5])


def test_the_same_device_is_fine():
    assert check_same_device("cuda:0", "cuda:0") is None


@pytest.mark.parametrize(
    "a, b", [("cpu", "cuda:0"), ("cuda:0", "cpu"), ("cuda:0", "cuda:1")]
)
def test_two_devices_are_refused_by_name(a, b):
    with pytest.raises(ValueError) as error:
        check_same_device(a, b)
    assert a in str(error.value)
    assert b in str(error.value)
