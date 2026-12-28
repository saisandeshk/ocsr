import numpy as np


def make_tensor_record(
    data: np.ndarray, device: str = "cpu", requires_grad: bool = False
) -> dict:
    """A record {"data": data, "device": device, "requires_grad": requires_grad},
    with data itself and no copy."""
    return {"data": data, "device": device, "requires_grad": requires_grad}


def add_records(a: dict, b: dict) -> dict:
    """A new record with the sum of both.

    Raises a ValueError when they are on different devices.
    """
    if a["device"] != b["device"]:
        raise ValueError(
            f"cannot add a tensor on {a['device']} to one on {b['device']}"
        )
    return make_tensor_record(
        a["data"] + b["data"], a["device"], a["requires_grad"] or b["requires_grad"]
    )


def detach_record(rec: dict) -> dict:
    """A new record around the same array, that needs no gradient."""
    return {**rec, "requires_grad": False}


def to_device_record(rec: dict, device: str) -> dict:
    """The record on this device: rec itself if it is there already,
    else a new one with a copy of the data."""
    return (
        rec
        if rec["device"] == device
        else {**rec, "data": rec["data"].copy(), "device": device}
    )
