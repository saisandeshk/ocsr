import numpy as np


def init_linear_params(
    rng: np.random.Generator, in_features: int, out_features: int, device: str = "cpu"
) -> dict:
    """The parameters of a linear layer, {"W": record, "b": record},
    on this device and requiring a gradient.

    W: (in_features, out_features), normal with standard deviation
    sqrt(2 / in_features). b: (out_features,), zeros. Both are float32.
    """
    W = rng.normal(0.0, np.sqrt(2.0 / in_features), size=(in_features, out_features))
    b = np.zeros(out_features)
    return {
        name: {"data": data.astype(np.float32), "device": device, "requires_grad": True}
        for name, data in (("W", W), ("b", b))
    }


def linear_forward(x: dict, params: dict) -> dict:
    """x W + b as a new record. x: (batch, in_features).
    The result: (batch, out_features).

    Raises a ValueError when the devices differ or the shapes do not fit.
    """
    W, b = params["W"], params["b"]
    devices = {t["device"] for t in (x, W, b)}
    if len(devices) > 1:
        raise ValueError(
            f"x, W and b must be on one device, and are on {', '.join(sorted(devices))}"
        )
    if x["data"].shape[-1] != W["data"].shape[0]:
        raise ValueError(
            f"x has {x['data'].shape[-1]} features, and W takes {W['data'].shape[0]}"
        )
    return {
        "data": x["data"] @ W["data"] + b["data"],
        "device": x["device"],
        "requires_grad": any(t["requires_grad"] for t in (x, W, b)),
    }
