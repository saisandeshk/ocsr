import numpy as np


class Replay:
    """The last steps of a player, each state stored once."""

    def __init__(self, capacity: int, shape: tuple[int, ...], dtype: type):
        """Room for `capacity` steps, whose states have this shape and type."""
        ...

    def add(self, state: np.ndarray, action: int, reward: float, done: bool) -> None:
        """Puts in one step, in the place of the oldest one if there is no room left."""
        ...

    def __len__(self) -> int:
        """The number of steps from which one can learn at the moment."""
        ...

    def sample(self, n: int, rng: np.random.Generator) -> dict[str, np.ndarray]:
        """n random steps: state and next_state, (n, *shape), and action,
        reward and done, (n,)."""
        ...
