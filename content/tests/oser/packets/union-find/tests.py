import random

import pytest
from serving import fail, run


def groups(hosts, *commands):
    """The program gives these answers. A command is, for example, ("link A B", "3")."""
    r = run(input="".join(f"{line}\n" for line in [" ".join(hosts), *(c for c, _ in commands)]).encode(), within=3)
    if r.returncode:
        fail(f"The program ended with status {r.returncode}: {r.stderr.decode(errors='replace')[:300]}")
    got = r.stdout.decode(errors="replace").splitlines()
    for i, (command, want) in enumerate(commands):
        if i >= len(got) or got[i] != want:
            before = [f"  {c}\n" for c, _ in commands[max(0, i - 8) : i]]
            fail(f"{command} should print {want}, but it prints {got[i] if i < len(got) else 'nothing'}. Before it came\n{'  ...' + chr(10) if i > 8 else ''}{''.join(before) or '  nothing'}")
    if len(got) != len(commands):
        fail(f"There were {len(commands)} commands, but the program prints {len(got)} lines.")


def test_a_link_joins_two_hosts():
    groups("AB", ("link A B", "1"), ("same A B", "yes"))


def test_without_links_each_host_is_alone():
    groups("ABC", ("same A B", "no"), ("same C A", "no"), ("same B B", "yes"))


def test_the_example_of_the_exercise():
    groups("ABCD", ("link A B", "3"), ("link C D", "2"), ("same A C", "no"), ("link B C", "1"), ("link A B", "1"), ("same A D", "yes"))


def test_the_same_link_again_changes_nothing():
    groups("ABC", ("link A B", "2"), ("link A B", "2"), ("link B A", "2"), ("same A C", "no"))


def test_a_link_that_closes_a_ring_changes_nothing():
    groups("ABCDE", ("link A B", "4"), ("link B C", "3"), ("link C D", "2"), ("link D A", "2"), ("link A C", "2"), ("link D E", "1"))


def test_a_link_from_a_host_to_itself():
    groups("AB", ("link A A", "2"), ("same A B", "no"))


def test_a_link_joins_all_hosts_of_both_groups():
    links = [("link A B", "5"), ("link C B", "4"), ("link D E", "3"), ("link F E", "2"), ("link A D", "1")]
    groups("ABCDEF", *links, *((f"same {a} {b}", "yes") for a in "ABCDEF" for b in "ABCDEF"))


@pytest.mark.parametrize("order", ["ABCDEFGH", "HGFEDCBA", "DBACHFEG"])
def test_the_order_of_the_links_does_not_matter(order):
    links = [(f"link {a} {b}", str(8 - i)) for i, (a, b) in enumerate(zip(order, order[1:]), 1)]
    groups("ABCDEFGH", ("same A H", "no"), *links, ("same A H", "yes"), ("same D E", "yes"))


def test_names_can_be_longer():
    groups(["printer", "router-1", "192.0.2.7"], ("link router-1 192.0.2.7", "2"), ("same printer 192.0.2.7", "no"), ("same 192.0.2.7 router-1", "yes"))


def test_one_host_is_one_group():
    groups("A", ("same A A", "yes"), ("link A A", "1"))


def test_it_agrees_with_a_slow_count():
    random.seed(1)
    for _ in range(20):
        hosts = [f"n{i}" for i in range(random.randint(1, 30))]
        group = {h: {h} for h in hosts}
        commands = []
        for _ in range(60):
            a, b = random.choice(hosts), random.choice(hosts)
            if random.random() < 0.4:
                group[a] |= group[b]
                for h in group[a]:
                    group[h] = group[a]
                commands.append((f"link {a} {b}", str(len({id(g) for g in group.values()}))))
            else:
                commands.append((f"same {a} {b}", "yes" if b in group[a] else "no"))
        groups(hosts, *commands)


MANY = 100000


@pytest.mark.parametrize("link", ["link h{0} h{1}", "link h{1} h{0}", "link h0 h{1}", "link h{1} h0"], ids=["in_a_row", "in_a_row_backward", "all_to_the_first", "the_first_to_all"])
def test_many_hosts_linked(link):
    commands = [(link.format(i, i + 1), str(MANY - 1 - i)) for i in range(MANY - 1)]
    commands += [(f"same h{i} h{MANY - 1 - i}", "yes") for i in range(0, MANY, 2)]
    groups([f"h{i}" for i in range(MANY)], *commands)
