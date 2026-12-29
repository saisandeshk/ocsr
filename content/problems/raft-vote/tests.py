import random
from copy import deepcopy

from _load import load_solution

mod = load_solution(__file__)
stand, vote, count = mod.stand, mod.vote, mod.count
Server, Request, Reply = mod.Server, mod.Request, mod.Reply


def test_a_candidate_votes_for_itself():
    server = Server("a", 3, [1, 4], term=6, voted_for="b")
    assert stand(server) == Request(7, "a", 4, 2)
    assert (server.term, server.role, server.voted_for) == (7, "candidate", "a")
    assert server.votes == {"a"}
    assert stand(Server("a", 3)) == Request(1, "a", 0, 0)


def test_a_single_server_leads_at_once():
    server = Server("a", 1, [1])
    stand(server)
    assert server.role == "leader" and server.term == 1


def test_only_one_vote_in_a_term():
    server = Server("x", 3)
    assert vote(server, Request(1, "a", 0, 0)) == Reply(1, True)
    assert vote(server, Request(1, "b", 5, 9)) == Reply(1, False)
    # The first one asks again, because the reply was lost.
    assert vote(server, Request(1, "a", 0, 0)) == Reply(1, True)
    assert vote(server, Request(2, "b", 0, 0)) == Reply(2, True)


def test_a_request_from_an_old_term_is_refused():
    server = Server("x", 3, term=5)
    assert vote(server, Request(4, "a", 4, 9)) == Reply(5, False)
    assert server.term == 5 and server.voted_for is None


def test_the_term_counts_before_the_length():
    def asked(last_term, length):
        return vote(
            Server("x", 3, [1, 2, 2], term=2), Request(3, "a", last_term, length)
        ).granted

    assert asked(2, 3) and asked(2, 4) and asked(3, 1)
    assert not asked(2, 2) and not asked(1, 50) and not asked(0, 0)


def test_a_larger_term_counts_even_if_the_vote_is_refused():
    server = Server(
        "x", 3, [1, 2, 2], term=2, voted_for="x", role="leader", votes={"x", "y"}
    )
    assert vote(server, Request(8, "a", 1, 1)) == Reply(8, False)
    assert (server.term, server.role) == (8, "follower")
    assert server.voted_for is None and server.votes == set()
    assert vote(server, Request(8, "b", 2, 3)).granted


def test_a_majority_of_all_servers_is_needed():
    server = Server("a", 4)
    stand(server)
    count(server, "b", Reply(1, True))
    count(server, "b", Reply(1, True))
    count(server, "c", Reply(1, False))
    assert server.role == "candidate" and server.votes == {"a", "b"}
    count(server, "d", Reply(1, True))
    assert server.role == "leader"


def test_old_replies_do_not_count():
    server = Server("a", 3)
    stand(server)
    stand(server)
    count(server, "b", Reply(1, True))
    assert server.role == "candidate" and server.votes == {"a"}
    count(server, "b", Reply(5, False))
    assert (server.role, server.term, server.votes) == ("follower", 5, set())
    count(server, "c", Reply(5, True))
    assert server.role == "follower" and server.votes == set()


def test_never_two_leaders_in_a_term_whatever_the_network_does():
    rng = random.Random(3)
    led = 0
    for _ in range(60):
        names = "abcde"[: rng.choice([3, 4, 5])]
        # The terms never go down along a log.
        logs = [
            sorted(rng.randint(1, 3) for _ in range(rng.randint(0, 4))) for _ in names
        ]
        servers = {n: Server(n, len(names), log, 3) for n, log in zip(names, logs)}
        leaders, mail = {}, []
        for _ in range(250):
            name = rng.choice(names)
            action = rng.random()
            if action < 0.04 and servers[name].role != "leader":
                request = stand(servers[name])
                mail += [(name, other, request) for other in names if other != name]
            elif action < 0.06:
                # A restart: only what was on the disk is still there.
                old = servers[name]
                servers[name] = Server(name, old.size, old.log, old.term, old.voted_for)
            elif mail:
                i = rng.randrange(len(mail))
                sender, to, message = mail[i] if rng.random() < 0.2 else mail.pop(i)
                if rng.random() < 0.1:
                    continue
                if isinstance(message, Request):
                    mail.append((to, sender, vote(servers[to], message)))
                else:
                    count(servers[to], sender, message)
            for server in servers.values():
                if server.role == "leader":
                    leaders.setdefault(server.term, set()).add(server.name)
                    quality = [(s.log[-1:], len(s.log)) for s in servers.values()]
                    own = (server.log[-1:], len(server.log))
                    assert 2 * sum(q <= own for q in quality) > len(names)
        assert all(len(who) == 1 for who in leaders.values())
        led += len(leaders)
    assert led > 60


def test_the_log_is_never_touched():
    server = Server("a", 3, [1, 1, 2], term=2)
    before = deepcopy(server.log)
    stand(server)
    vote(server, Request(9, "b", 7, 7))
    count(server, "b", Reply(12, False))
    assert server.log == before
