import random

import pytest

from _load import load_solution

_module = load_solution(__file__)
assign_requests, mean_latency = _module.assign_requests, _module.mean_latency

POLICIES = "round_robin", "least_requests", "earliest_free"


def _by_definition(requests, servers, policy):
    """Everything is looked up again for each request."""
    done = []
    for i, (arrival, duration) in enumerate(requests):
        of = [[end for s, end in done if s == server] for server in range(servers)]
        if policy == "round_robin":
            key = [(server - i) % servers for server in range(servers)]
        elif policy == "least_requests":
            key = [sum(end > arrival for end in ends) for ends in of]
        else:
            key = [max([arrival, *ends]) for ends in of]
        server = key.index(min(key))
        done.append((server, max([arrival, *of[server]]) + duration))
    return [s for s, _ in done], [end for _, end in done]


def test_one_server_is_a_queue():
    requests = [(0, 2), (1, 2), (9, 1)]
    for policy in POLICIES:
        assert assign_requests(requests, 1, policy) == ([0, 0, 0], [2, 4, 10])


def test_round_robin_does_not_look():
    requests = [(0, 10), (0, 1), (5, 1), (6, 1)]
    assert assign_requests(requests, 2, "round_robin") == ([0, 1, 0, 1], [10, 1, 11, 7])


def test_the_fewest_open_requests():
    # At time 2, server 0 has two short requests and server 1 a single long one.
    requests = [(0, 3), (0, 50), (1, 3), (2, 1)]
    assert assign_requests(requests, 2, "least_requests") == (
        [0, 1, 0, 1],
        [3, 50, 6, 51],
    )


def test_the_server_that_is_free_first():
    requests = [(0, 3), (0, 50), (1, 3), (2, 1)]
    assert assign_requests(requests, 2, "earliest_free") == (
        [0, 1, 0, 0],
        [3, 50, 6, 7],
    )


def test_equal_servers_are_taken_from_the_lowest():
    requests = [(0, 5), (0, 5), (0, 5), (20, 1), (30, 1)]
    for policy in ("least_requests", "earliest_free"):
        # At times 20 and 30 all are idle again, whatever they did before.
        assert assign_requests(requests, 3, policy)[0] == [0, 1, 2, 0, 0]


def test_a_request_that_ends_right_now_is_finished():
    assert assign_requests([(0, 4), (0, 9), (4, 1)], 2, "least_requests")[0] == [
        0,
        1,
        0,
    ]


def test_random_requests_against_the_definition():
    rng = random.Random(0)
    for _ in range(60):
        times = sorted(rng.randint(0, 30) for _ in range(20))
        requests = [(t, rng.choice([1, 2, 3, 15])) for t in times]
        for policy in POLICIES:
            assert assign_requests(requests, 3, policy) == _by_definition(
                requests, 3, policy
            )


def test_looking_pays_off_when_requests_differ():
    rng = random.Random(1)
    requests = [(i, rng.choice([1, 1, 1, 1, 20])) for i in range(400)]
    late = [
        mean_latency(requests, assign_requests(requests, 6, policy)[1])
        for policy in POLICIES
    ]
    assert late[0] > late[1] >= late[2]


def test_the_mean_latency_by_hand():
    assert mean_latency([(0, 10), (1, 1)], [10, 11]) == 10
    assert mean_latency([], []) == 0


def test_an_unknown_policy():
    with pytest.raises(ValueError):
        assign_requests([(0, 1)], 2, "random")


def test_no_requests_and_an_unchanged_list():
    assert assign_requests([], 3, "least_requests") == ([], [])
    requests = [(0, 1), (2, 3)]
    assign_requests(requests, 2, "earliest_free")
    assert requests == [(0, 1), (2, 3)]
