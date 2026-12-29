from typing import NamedTuple


def respond(secret: int, nonce: int, challenge: int, group: "Group") -> int:
    """The answer of somebody who knows the secret, a number below q."""
    ...


def verify(public: int, proof: tuple[int, int, int], group: "Group") -> bool:
    """Whether (commitment, challenge, response) proves that its maker knows
    the secret behind `public`."""
    ...


def extract(
    one: tuple[int, int, int], two: tuple[int, int, int], group: "Group"
) -> int:
    """The secret, from two proofs with the same commitment."""
    ...


def simulate(
    public: int, challenge: int, response: int, group: "Group"
) -> tuple[int, int, int]:
    """A proof with this challenge and response that `verify` accepts,
    made without the secret."""
    ...


# Ready to use:


class Group(NamedTuple):
    """The powers of g modulo the prime p. There are q of them, a prime too."""

    p: int
    q: int
    g: int
