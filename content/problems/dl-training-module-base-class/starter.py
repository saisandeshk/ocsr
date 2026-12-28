import numpy as np


class Module:
    """Something with parameters of its own and with children, which are modules too."""

    def __init__(self):
        self._parameters: dict[str, np.ndarray] = {}
        self._modules: dict[str, "Module"] = {}

    def register_parameter(self, name: str, value: np.ndarray) -> None:
        """Stores an array as a parameter of this module."""
        ...

    def register_module(self, name: str, module: "Module") -> None:
        """Stores another module as a child of this one."""
        ...

    def parameters(self) -> list[np.ndarray]:
        """The arrays of this module and then those of its children, to any depth.

        The same array comes only once.
        """
        ...
