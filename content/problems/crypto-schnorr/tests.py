import random
from collections import Counter

import pytest

from _load import load_solution

mod = load_solution(__file__)
respond, verify = mod.respond, mod.verify
extract, simulate = mod.extract, mod.simulate

SMALL = mod.Group(23, 11, 4)
OTHER = mod.Group(47, 23, 2)
LARGE = mod.Group(4611686018427394499, 2305843009213697249, 4)


def proof(secret, nonce, challenge, group):
    return (
        pow(group.g, nonce, group.p),
        challenge,
        respond(secret, nonce, challenge, group),
    )


def test_the_response_is_a_line_through_the_nonce():
    assert respond(7, 5, 0, SMALL) == 5
    assert respond(7, 5, 3, SMALL) == 4 and respond(7, 5, 9, SMALL) == 2


def test_every_honest_proof_is_accepted():
    for group in (SMALL, OTHER):
        for x in range(1, group.q):
            y = pow(group.g, x, group.p)
            assert all(
                verify(y, proof(x, k, c, group), group)
                for k in range(group.q)
                for c in range(group.q)
            )


def test_any_other_response_is_refused():
    y = pow(4, 7, 23)
    t, c, s = proof(7, 5, 3, SMALL)
    assert [verify(y, (t, c, r), SMALL) for r in range(11)] == [
        r == s for r in range(11)
    ]


def test_a_proof_holds_for_its_own_secret_only():
    p = proof(7, 5, 3, SMALL)
    assert [x for x in range(11) if verify(pow(4, x, 23), p, SMALL)] == [7]


def test_numbers_outside_the_group_are_refused():
    # 22 is -1 modulo 23. Its square is 1, so the equation holds for even challenges.
    assert pow(4, 6, 23) == pow(4, 6, 23) * pow(22, 2, 23) % 23
    assert verify(22, (pow(4, 6, 23), 2, 6), SMALL) is False
    y = pow(4, 7, 23)
    t, c, s = proof(7, 5, 3, SMALL)
    assert verify(y, (t + 23, c, s), SMALL) is False
    assert verify(y + 23, (t, c, s), SMALL) is False
    assert verify(0, (0, 1, 3), SMALL) is False


def test_two_answers_give_the_secret_away():
    for x in range(11):
        for c in range(1, 11):
            assert extract(proof(x, 8, 0, SMALL), proof(x, 8, c, SMALL), SMALL) == x
            assert extract(proof(x, 8, c, SMALL), proof(x, 8, 0, SMALL), SMALL) == x


def test_other_pairs_of_proofs_give_nothing():
    with pytest.raises(ValueError):
        extract(proof(7, 5, 3, SMALL), proof(7, 6, 4, SMALL), SMALL)
    with pytest.raises(ValueError):
        extract(proof(7, 5, 3, SMALL), proof(7, 5, 3, SMALL), SMALL)


def test_a_proof_without_the_secret_is_accepted():
    for group in (SMALL, OTHER):
        y = pow(group.g, 9, group.p)
        for c in range(group.q):
            for s in range(group.q):
                made = simulate(y, c, s, group)
                assert made[1:] == (c, s) and verify(y, made, group)


def test_simulated_proofs_are_the_real_ones():
    y = pow(4, 7, 23)
    real = Counter(proof(7, k, c, SMALL) for k in range(11) for c in range(11))
    made = Counter(simulate(y, c, s, SMALL) for c in range(11) for s in range(11))
    assert real == made


def test_whoever_bets_on_a_challenge_can_answer_no_other():
    y = pow(4, 7, 23)
    t, _, s = simulate(y, 6, 2, SMALL)
    accepted = {
        (c, r) for c in range(11) for r in range(11) if verify(y, (t, c, r), SMALL)
    }
    assert (6, s) in accepted and len(accepted) == 11
    assert [c for c in range(11) if (c, s) in accepted] == [6]


def test_numbers_of_sixty_bits_work_too():
    rng = random.Random(0)
    x, k, c, d = (rng.randrange(1, LARGE.q) for _ in range(4))
    y = pow(LARGE.g, x, LARGE.p)
    one, two = proof(x, k, c, LARGE), proof(x, k, d, LARGE)
    assert verify(y, one, LARGE) and verify(y, two, LARGE)
    assert not verify(y, (one[0], d, one[2]), LARGE)
    assert extract(one, two, LARGE) == x
    assert verify(y, simulate(y, c, d, LARGE), LARGE)
