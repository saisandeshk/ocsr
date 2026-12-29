import ipaddress
import random
import time

import pytest

from _load import load_solution

mod = load_solution(__file__)
Routes = mod.Routes


def text(number):
    return str(ipaddress.IPv4Address(number))


def test_the_longest_prefix_wins_in_any_order():
    entries = [
        ("192.168.0.0/16", "a"),
        ("192.168.4.0/22", "b"),
        ("192.168.5.0/24", "c"),
    ]
    for order in (entries, entries[::-1]):
        routes = Routes()
        for entry in order:
            routes.add(*entry)
        found = [routes.find(f"192.168.{i}.77") for i in (0, 3, 4, 5, 7, 8)]
        assert found == ["a", "a", "b", "c", "b", "a"]


def test_an_address_that_nobody_knows():
    routes = Routes()
    assert routes.find("1.2.3.4") is None
    routes.add("1.2.3.0/25", "x")
    assert routes.find("1.2.3.127") == "x" and routes.find("1.2.3.128") is None


def test_the_shortest_and_the_longest_prefix():
    routes = Routes()
    routes.add("0.0.0.0/0", "out")
    routes.add("9.9.9.9/32", "one")
    assert routes.find("9.9.9.9") == "one" and routes.find("9.9.9.8") == "out"
    assert routes.find("255.255.255.255") == routes.find("0.0.0.0") == "out"


def test_bits_behind_the_length_do_not_matter():
    routes = Routes()
    routes.add("10.1.2.3/16", "first")
    routes.add("10.1.255.0/16", "second")
    assert routes.find("10.1.0.0") == "second"
    routes.remove("10.1.9.9/16")
    assert routes.find("10.1.0.0") is None


def test_equal_beginnings_of_different_lengths_are_different_entries():
    routes = Routes()
    routes.add("10.0.0.0/8", "short")
    routes.add("10.0.0.0/24", "long")
    routes.remove("10.0.0.0/24")
    assert routes.find("10.0.0.1") == "short"
    with pytest.raises(KeyError):
        routes.remove("10.0.0.0/24")
    with pytest.raises(KeyError):
        routes.remove("10.0.0.0/9")


def test_random_tables_against_the_library():
    rng = random.Random(1)
    for _ in range(30):
        routes, networks = Routes(), {}
        for i in range(60):
            length = rng.choice([0, 1, 7, 8, 9, 20, 31, 32])
            number = rng.getrandbits(3) << 29 | rng.getrandbits(4)
            net = ipaddress.ip_network(f"{text(number)}/{length}", strict=False)
            routes.add(f"{text(number)}/{length}", f"hop {i}")
            networks[net] = f"hop {i}"
        for net in rng.sample(sorted(networks), min(5, len(networks))):
            routes.remove(str(net))
            del networks[net]
        for _ in range(60):
            address = ipaddress.ip_address(
                rng.getrandbits(3) << 29 | rng.getrandbits(4)
            )
            fits = [n for n in networks if address in n]
            want = networks[max(fits, key=lambda n: n.prefixlen)] if fits else None
            assert routes.find(str(address)) == want


def test_a_large_table_is_no_slower():
    rng = random.Random(2)
    routes = Routes()
    prefixes = [
        f"{text(rng.getrandbits(32))}/{rng.randint(12, 28)}" for _ in range(100_000)
    ]
    addresses = [text(rng.getrandbits(32)) for _ in range(50_000)]
    began = time.thread_time()
    for prefix in prefixes:
        routes.add(prefix, "x")
    for address in addresses:
        routes.find(address)
    assert time.thread_time() - began < 2.5
