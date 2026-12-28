import numpy as np


class Module:
    """Something with parameters of its own and with children, which are modules too."""

    def __init__(self):
        self._parameters: dict[str, np.ndarray] = {}
        self._modules: dict[str, "Module"] = {}

    def register_parameter(self, name: str, value: np.ndarray) -> None:
        """Stores an array as a parameter of this module."""
        self._parameters[name] = value

    def register_module(self, name: str, module: "Module") -> None:
        """Stores another module as a child of this one."""
        self._modules[name] = module

    def parameters(self) -> list[np.ndarray]:
        """The arrays of this module and then those of its children, to any depth.

        The same array comes only once.
        """
        found = list(self._parameters.values())
        for child in self._modules.values():
            found += child.parameters()
        return list(
            {id(p): p for p in found}.values()
        )  # a dictionary keeps the place of the first
