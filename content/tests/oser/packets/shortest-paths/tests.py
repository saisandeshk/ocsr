import heapq
import random

import pytest
from serving import fail, run

MOST = 2**63 - 1


def least(links, hosts, start, cost):
    """What the best path to each reachable host costs."""
    near = {h: [] for h in hosts}
    for a, b, delay in links:
        near.setdefault(a, []).append((b, cost(delay)))
        near.setdefault(b, []).append((a, cost(delay)))
    best, waiting = {}, [(0, start)]
    while waiting:
        far, host = heapq.heappop(waiting)
        if host not in best:
            best[host] = far
            for n, more in near[host]:
                heapq.heappush(waiting, (far + more, n))
    return best


def ask(network, start, goal):
    links = [(a, b, d) for a, b, d in (line.split() for line in network.splitlines() if " " in line)]
    asked = f"delays {start} {goal}" + (f" for {', '.join(f'{a}-{b} {d}' for a, b, d in links)}" if len(links) < 12 else "")
    return links, asked, run(start, goal, input=network.encode())


def delays(network, start, goal):
    """Asks the program for the way, and compares all it says."""
    links, asked, r = ask(network, start, goal)
    if r.returncode:
        fail(f"{asked} ended with status {r.returncode}: {r.stderr.decode(errors='replace')}")
    text = r.stdout.decode(errors="replace")
    links = [(a, b, int(d)) for a, b, d in links]
    cost = {(a, b): d for x, y, d in links for a, b in ((x, y), (y, x))}
    hosts = [line for line in network.splitlines() if " " not in line]
    best = least(links, hosts, start, lambda delay: delay)
    if goal not in best:
        if text != "no path\n":
            fail(f"{asked}: there is no path, but the program prints\n{text[:300]}")
        return
    said = {line.split()[0]: line.split()[1:] for line in text.splitlines() if line.strip()}
    if list(said) != ["hops", "path", "delay", "next"] or len(text.splitlines()) != 4:
        fail(f"{asked} should print the four lines hops, path, delay and next. It prints\n{text[:300]}")
    for name in ("hops", "path"):
        way = said[name]
        if way[:1] != [start] or way[-1:] != [goal] or any(link not in cost for link in zip(way, way[1:])):
            fail(f"{asked}: this is not a path from {start} to {goal}: {name} {' '.join(way)[:200]}")
    fewest = least(links, hosts, start, lambda delay: 1)[goal]
    if len(said["hops"]) != fewest + 1:
        fail(f"{asked}: a path of {fewest} links is enough, but this one has {len(said['hops']) - 1}: hops {' '.join(said['hops'])[:200]}")
    total = sum(cost[link] for link in zip(said["path"], said["path"][1:]))
    if total != best[goal]:
        fail(f"{asked}: a delay of {best[goal]} is possible, but this path has {total}: path {' '.join(said['path'])[:200]}")
    if said["delay"] != [str(total)]:
        fail(f"{asked}: the path {' '.join(said['path'])[:200]} has the delay {total}, but the program says delay {' '.join(said['delay'])}")
    if said["next"] != said["path"][1:2]:
        fail(f"{asked}: next should be {said['path'][1]}, the second host of the path, but it is {' '.join(said['next'])}")


def refuses(network, start, goal, why):
    _, asked, r = ask(network, start, goal)
    if r.returncode != 2 or r.stdout:
        fail(f"{asked}: {why}. The program should print nothing and end with status 2, but it ends with {r.returncode} and prints\n{r.stdout.decode(errors='replace')[:300]}")


EXAMPLE = "A C 9\nA B 2\nB C 3\nD\n"


def test_the_example_of_the_exercise():
    delays(EXAMPLE, "A", "C")


def test_a_host_without_links_has_no_route():
    delays(EXAMPLE, "A", "D")
    delays(EXAMPLE, "D", "A")


def test_the_way_back_has_the_same_delay():
    delays(EXAMPLE, "C", "A")


def test_a_direct_link_can_be_the_best():
    delays("A C 4\nA B 2\nB C 3\n", "A", "C")


def test_the_nearest_neighbor_can_be_the_wrong_way():
    delays("A B 1\nB D 100\nA C 5\nC D 5\n", "A", "D")
    delays("A B 2\nB C 2\nC F 2\nA D 3\nD F 2\n", "A", "F")


def test_a_better_path_that_is_found_later():
    delays("A B 10\nA C 1\nC D 1\nD E 1\nE B 1\nB F 1\n", "A", "F")
    delays("A B 7\nA C 3\nC B 3\nC D 9\nB D 2\nD E 1\n", "A", "E")


def test_a_link_can_have_no_delay():
    delays("A B 0\nB C 0\nA C 1\n", "A", "C")
    delays("A B 0\nB C 0\nC A 0\nC D 0\n", "A", "D")


def test_many_networks():
    random.seed(1)
    for _ in range(60):
        hosts = [f"n{i}" for i in range(random.randint(2, 10))]
        links = {tuple(sorted(random.sample(hosts, 2))) for _ in range(random.randint(1, 20))}
        lines = [f"{a} {b} {random.randint(0, 12)}\n" for a, b in (random.sample(link, 2) for link in sorted(links))]
        delays("".join(lines + [f"{h}\n" for h in hosts]), hosts[0], hosts[-1])


def test_a_large_network():
    random.seed(2)
    links = {tuple(sorted(random.sample(range(2000), 2))) for _ in range(8000)} | {(i, i + 1) for i in range(1999)}
    delays("".join(f"h{a} h{b} {random.randint(1, 1000)}\n" for a, b in sorted(links)), "h0", "h1999")


def test_delays_that_need_more_than_32_bits():
    delays("A B 3000000000\nB C 3000000000\nA C 7000000000\n", "A", "C")
    delays(f"A B {MOST - 1}\nB C 1\n", "A", "C")


def test_a_path_that_is_too_long_does_not_hide_a_good_one():
    delays(f"A B {MOST}\nB C {MOST}\nC D {MOST}\nA D 7\n", "A", "D")
    delays(f"A B {MOST}\nB C {MOST}\nC D 5\nA E 7\nE D 7\n", "A", "D")


def test_the_least_delay_is_too_large():
    for network in (f"A B {MOST}\nB C 1\n", f"A B {MOST}\nB C {MOST}\n", f"A B {MOST}\nB D {MOST}\nD C {MOST}\n"):
        refuses(network, "A", "C", "Even the least delay is larger than 9223372036854775807")


def test_a_negative_delay_is_refused():
    refuses("A B 2\nB C -1\n", "A", "C", "One delay is negative")
    refuses("A B 2\nC D -1\n", "A", "B", "One delay is negative, even if it is not on the way")


def test_a_delay_that_is_no_number_is_refused():
    for delay in ("x", "3x", "1.5", str(MOST + 1), "99999999999999999999999"):
        refuses(f"A B 2\nB C {delay}\n", "A", "B", f"{delay} is not a whole number up to 9223372036854775807")


@pytest.mark.parametrize("start, goal", [("X", "A"), ("A", "X")])
def test_a_host_that_is_not_in_the_network(start, goal):
    refuses(EXAMPLE, start, goal, "X is not in the network")
