import random

import pytest
from serving import fail, run


class Network:
    def __init__(self, links, *hosts):
        self.links = [tuple(link) for link in links]
        self.near = {h: [] for h in hosts}
        for a, b in self.links:
            self.near.setdefault(a, []).append(b)
            self.near.setdefault(b, []).append(a)
        self.text = "".join(f"{a} {b}\n" for a, b in self.links) + "".join(f"{h}\n" for h in hosts)

    def steps(self, start):
        """How many links each reachable host is away."""
        far, last = {start: 0}, [start]
        while last:
            last = [far.setdefault(n, far[h] + 1) and n for h in last for n in self.near[h] if n not in far]
        return far


def short(words):
    return " ".join(words) if len(words) < 12 else " ".join(words[:5]) + f" ... {words[-1]} ({len(words)} hosts)"


def hops(network, start, goal):
    """Asks the program for the way, and compares all it says. Returns the path."""
    r = run(start, goal, input=network.text.encode())
    asked = f"hops {start} {goal}" + (f" for the links {', '.join(a + '-' + b for a, b in network.links)}" if len(network.links) < 12 else "")
    if r.returncode:
        fail(f"{asked} ended with status {r.returncode}: {r.stderr.decode(errors='replace')}")
    lines = [line.split() for line in r.stdout.decode(errors="replace").splitlines()]
    if [line[:1] for line in lines[:2]] != [["reachable"], ["inspected"]] or len(lines) != 3 or not lines[2]:
        fail(f"{asked} should print the three lines reachable, inspected, and path or no path. It prints\n{r.stdout.decode(errors='replace')[:300]}")
    far = network.steps(start)
    found = lines[0][1:]
    if len(found) != len(set(found)):
        fail(f"{asked}: a host is there more than once: reachable {short(found)}")
    if set(found) != set(far):
        fail(f"{asked}: reachable are {short(sorted(far))}, but the program says {short(found)}")
    looks = sum(len(network.near[h]) for h in far)
    if lines[1][1:] != [str(looks)]:
        fail(f"{asked}: the neighbor lists of the reachable hosts have {looks} entries together, but the program says {' '.join(lines[1])}")
    if goal not in far:
        if lines[2] != ["no", "path"]:
            fail(f"{asked}: there is no path, but the program says {short(lines[2])}")
        return None
    path = lines[2][1:]
    if lines[2][0] != "path" or path[:1] != [start] or path[-1:] != [goal] or any(b not in network.near[a] for a, b in zip(path, path[1:])):
        fail(f"{asked}: this is not a path from {start} to {goal}: {short(lines[2])}")
    if len(path) != far[goal] + 1:
        fail(f"{asked}: a path of {far[goal]} links is enough, but this one has {len(path) - 1}: {short(path)}")
    return path


EXAMPLE = Network(["AB", "BC", "CA", "CD"], "E")


def test_the_example_of_the_exercise():
    assert hops(EXAMPLE, "A", "D") == ["A", "C", "D"]


def test_a_host_without_links_cannot_be_reached():
    hops(EXAMPLE, "A", "E")


def test_a_host_without_links_reaches_only_itself():
    hops(EXAMPLE, "E", "A")
    hops(EXAMPLE, "E", "E")


def test_a_path_from_a_host_to_itself():
    hops(EXAMPLE, "A", "A")


def test_a_link_leads_both_ways():
    hops(Network(["AB", "BC"]), "C", "A")
    hops(EXAMPLE, "D", "B")


def test_two_networks_that_are_not_connected():
    two = Network(["AB", "BC", "XY", "YZ", "ZX"])
    hops(two, "A", "Z")
    hops(two, "X", "Z")
    hops(two, "A", "C")


def test_the_short_way_around_a_ring():
    ring = Network([(str(i), str((i + 1) % 9)) for i in range(9)])
    for goal in range(9):
        hops(ring, "0", str(goal))


def test_a_shortcut_that_is_found_late():
    for links in (["AB", "BC", "CD", "DE", "AE"], ["AE", "AB", "BC", "CD", "DE"], ["AB", "AC", "BD", "CE", "DE", "BE", "EF"]):
        hops(Network(links), "A", links[-1][1])


def test_a_host_can_also_have_a_line_of_its_own():
    hops(Network(["AB", "BC"], "B", "D", "A"), "A", "C")


def test_names_can_be_longer():
    hops(Network([("printer", "router-1"), ("router-1", "192.0.2.7"), ("192.0.2.7", "print")]), "printer", "print")


def test_every_host_is_visited_once_when_all_are_linked():
    names = [f"h{i}" for i in range(40)]
    hops(Network([(a, b) for a in names for b in names if a < b]), "h0", "h39")


def test_many_networks():
    random.seed(1)
    for i in range(60):
        names = [f"n{j}" for j in range(random.randint(2, 12))]
        links = {tuple(sorted(random.sample(names, 2))) for _ in range(random.randint(0, 16))}
        links = [random.sample(link, 2) for link in sorted(links)]
        hops(Network(links, *names), names[0], names[-1])


def test_a_long_row_of_hosts():
    hops(Network([(f"h{i}", f"h{i + 1}") for i in range(1999)]), "h0", "h1999")


def test_a_grid_has_many_shortest_paths():
    side = 40
    links = [(f"{x},{y}", f"{x + dx},{y + dy}") for x in range(side) for y in range(side) for dx, dy in ((0, 1), (1, 0)) if x + dx < side and y + dy < side]
    hops(Network(links), "0,0", "39,39")


@pytest.mark.parametrize("start, goal", [("X", "A"), ("A", "X")])
def test_a_host_that_is_not_in_the_network(start, goal):
    r = run(start, goal, input=EXAMPLE.text.encode())
    assert (r.returncode, r.stdout) == (2, b"")
