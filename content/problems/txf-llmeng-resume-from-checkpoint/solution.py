import numpy as np


class Pages:
    """Endless batches of row numbers from 0 to n - 1, shuffled anew in each epoch,
    from a place that can be saved."""

    def __init__(self, n: int, batch: int, seed: int):
        self.n, self.batch, self.seed = n, batch, seed
        self.load({"epoch": 0, "done": 0})

    def __iter__(self):
        return self

    def __next__(self) -> np.ndarray:
        """The next batch of row numbers, (batch,)."""
        pieces, missing = [], self.batch
        while missing:
            if self.done == self.n:
                self.load({"epoch": self.epoch + 1, "done": 0})
            piece = self.order[self.done : self.done + missing]
            pieces.append(piece)
            self.done += len(piece)
            missing -= len(piece)
        return np.concatenate(pieces)

    def state(self) -> dict:
        """Where it stands, as a small dictionary of whole numbers."""
        return {"epoch": self.epoch, "done": self.done}

    def load(self, state: dict) -> None:
        """Goes to the place that state() has given."""
        self.epoch, self.done = state["epoch"], state["done"]
        self.order = np.random.default_rng([self.seed, self.epoch]).permutation(self.n)
