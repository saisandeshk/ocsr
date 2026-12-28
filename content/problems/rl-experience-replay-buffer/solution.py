import numpy as np


class Replay:
    """The last steps of a player, each state stored once."""

    def __init__(self, capacity: int, shape: tuple[int, ...], dtype: type):
        """Room for `capacity` steps, whose states have this shape and type."""
        self.capacity = capacity
        self.added = 0  # step number i stands at i % capacity
        self.state = np.zeros((capacity, *shape), dtype)
        self.action = np.zeros(capacity, np.int64)
        self.reward = np.zeros(capacity, np.float32)
        self.done = np.zeros(capacity, bool)

    def add(self, state: np.ndarray, action: int, reward: float, done: bool) -> None:
        """Puts in one step, in the place of the oldest one if there is no room left."""
        i = self.added % self.capacity
        self.state[i], self.action[i], self.reward[i], self.done[i] = (
            state,
            action,
            reward,
            done,
        )
        self.added += 1

    def __len__(self) -> int:
        """The number of steps from which one can learn at the moment."""
        kept = min(self.added, self.capacity)
        waits = (
            kept > 0 and not self.done[(self.added - 1) % self.capacity]
        )  # for the state after it
        return kept - int(waits)

    def sample(self, n: int, rng: np.random.Generator) -> dict[str, np.ndarray]:
        """n random steps: state and next_state, (n, *shape), and action,
        reward and done, (n,)."""
        oldest = max(0, self.added - self.capacity)
        steps = oldest + rng.integers(len(self), size=n)
        i = steps % self.capacity
        after = self.state[(steps + 1) % self.capacity]
        after[self.done[i]] = 0
        return {
            "state": self.state[i],
            "action": self.action[i],
            "reward": self.reward[i],
            "next_state": after,
            "done": self.done[i],
        }
