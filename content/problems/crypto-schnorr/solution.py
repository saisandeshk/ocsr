from typing import NamedTuple


def respond(secret: int, nonce: int, challenge: int, group: "Group") -> int:
    """The answer of somebody who knows the secret, a number below q."""
    return (nonce + challenge * secret) % group.q


def verify(public: int, proof: tuple[int, int, int], group: "Group") -> bool:
    """Whether (commitment, challenge, response) proves that its maker knows
    the secret behind `public`."""
    p, q, g = group
    commitment, challenge, response = proof
    if not all(1 <= z < p and pow(z, q, p) == 1 for z in (public, commitment)):
        return False
    return pow(g, response, p) == commitment * pow(public, challenge, p) % p


def extract(
    one: tuple[int, int, int], two: tuple[int, int, int], group: "Group"
) -> int:
    """The secret, from two proofs with the same commitment."""
    (t1, c1, s1), (t2, c2, s2) = one, two
    if t1 != t2 or (c1 - c2) % group.q == 0:
        raise ValueError("one commitment and two different challenges are needed")
    return (s1 - s2) * pow(c1 - c2, -1, group.q) % group.q


def simulate(
    public: int, challenge: int, response: int, group: "Group"
) -> tuple[int, int, int]:
    """A proof with this challenge and response that `verify` accepts,
    made without the secret."""
    p, _, g = group
    commitment = pow(g, response, p) * pow(public, -challenge, p) % p
    return commitment, challenge, response


# Ready to use:


class Group(NamedTuple):
    """The powers of g modulo the prime p. There are q of them, a prime too."""

    p: int
    q: int
    g: int
