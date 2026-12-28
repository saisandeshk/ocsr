from collections.abc import Callable

import numpy as np

Policy = Callable[[np.ndarray, np.ndarray, np.random.Generator], int]


def run(
    policy: Policy, rates: np.ndarray, rounds: int, rng: np.random.Generator
) -> np.ndarray:
    """The regret after each round, shape (rounds,),
    of a rule that plays on arms with these true rates."""
    wins, losses = np.zeros((2, len(rates)), dtype=int)
    lost = np.zeros(rounds)
    for t in range(rounds):
        arm = policy(wins, losses, rng)
        if rng.random() < rates[arm]:
            wins[arm] += 1
        else:
            losses[arm] += 1
        lost[t] = rates.max() - rates[arm]
    return np.cumsum(lost)


# Ready to use:


def greedy(wins: np.ndarray, losses: np.ndarray, rng: np.random.Generator) -> int:
    """The arm with the best mean so far. Arms without a pull come first."""
    pulls = wins + losses
    return int(np.argmax(np.where(pulls == 0, np.inf, wins / np.maximum(pulls, 1))))


def thompson(wins: np.ndarray, losses: np.ndarray, rng: np.random.Generator) -> int:
    """The arm with the largest of one plausible rate per arm."""
    return int(np.argmax(rng.beta(1 + wins, 1 + losses)))
