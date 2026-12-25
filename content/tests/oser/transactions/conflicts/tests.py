import json
import os
import subprocess

import pytest

PROGRAM = json.loads(os.environ["PROGRAM"])


def fail(text):
    pytest.fail(text, pytrace=False)


def explain(history):
    """The edges, and the words of the last line."""
    r = subprocess.run([*PROGRAM, "explain"], input=history + "\n", capture_output=True, text=True, timeout=5)
    if r.returncode:
        fail(f"For {history} the program ended with status {r.returncode}.")
    lines = [line.split() for line in r.stdout.splitlines()]
    if not lines or not lines[-1] or lines[-1][0] not in ("order", "cycle"):
        fail(f"For {history} the last line should begin with order or cycle. The program printed:\n{r.stdout}")
    return [" ".join(line) for line in lines[:-1]], lines[-1]


def edges(history, *want):
    got, _ = explain(history)
    for edge in want:
        if edge not in got:
            fail(f"For {history} there should be an edge {edge}. The edges printed: {', '.join(got) or 'none'}.")
    for edge in got:
        if edge not in want:
            fail(f"For {history} there should be no edge {edge}.")
        if got.count(edge) > 1:
            fail(f"For {history} the edge {edge} is printed {got.count(edge)} times.")


def order(history):
    got, (word, *who) = explain(history)
    if word != "order":
        fail(f"{history} has no cycle, but the program found: {word} {' '.join(who)}")
    if sorted(who) != sorted({op[1] for op in history.split()}):
        fail(f"In the order for {history} each transaction should be named once. It is: {' '.join(who)}")
    for edge in got:
        a, b, key = edge.split()
        if who.index(a) > who.index(b):
            fail(f"For {history} the order {' '.join(who)} puts {b} before {a}, against the edge {edge}.")
    return who


def cycle(history):
    got, (word, *way) = explain(history)
    said = " ".join([word, *way])
    if word != "cycle":
        fail(f"{history} has a cycle, but the program printed: {said}")
    who, keys = way[::2], way[1::2]
    if len(way) < 5 or len(way) % 2 == 0 or who[0] != who[-1]:
        fail(f"A cycle should end with the transaction it began with, with a key between each two. It is: {said}")
    if len(set(who)) != len(who) - 1:
        fail(f"Only the first transaction of a cycle is named twice. It is: {said}")
    for a, key, b in zip(who, keys, who[1:]):
        if f"{a} {b} {key}" not in got:
            fail(f"For {history} the program printed {said}, but no edge {a} {b} {key}.")
    return set(who)


def test_a_write_after_a_read_is_an_edge():
    edges("R1(x) W2(x)", "1 2 x")


def test_a_read_after_a_write_and_a_write_after_a_write_are_edges():
    edges("W1(x) R2(x)", "1 2 x")
    edges("W2(x) W1(x)", "2 1 x")


def test_two_reads_do_not_conflict():
    edges("R1(x) R2(x) W2(x)", "1 2 x")


def test_different_keys_do_not_conflict():
    edges("W1(x) W2(y) W3(z)")


def test_a_transaction_does_not_conflict_with_itself():
    edges("R1(x) W1(x) W1(x)")


def test_an_edge_that_has_several_reasons_is_printed_once():
    edges("W1(x) W1(x) R2(x) W2(x)", "1 2 x")


def test_two_keys_between_the_same_transactions_are_two_edges():
    edges("W1(x) W1(y) W2(x) W2(y)", "1 2 x", "1 2 y")
    edges("R1(x) W2(x) R2(y) W1(y)", "1 2 x", "2 1 y")


def test_all_earlier_operations_count_not_only_the_last():
    edges("W1(x) R2(x) R3(x)", "1 2 x", "1 3 x")
    edges("R1(x) R2(x) R3(x) W4(x)", "1 4 x", "2 4 x", "3 4 x")


def test_the_order_follows_the_edges():
    assert order("W3(x) R1(x) W1(y) R2(y)") == ["3", "1", "2"]
    order("W1(x) R2(x) R3(x) W2(y) W3(z) R4(y) R4(z)")


def test_transactions_without_conflicts_are_in_the_order_too():
    order("R1(x) W2(x) R3(y)")
    order("R5(a) R4(a) R9(b)")


def test_a_cycle_names_the_keys_that_caused_it():
    assert cycle("R1(x) W2(x) R2(y) W1(y)") == {"1", "2"}
    assert cycle("W1(x) R2(x) W2(y) R3(y) W3(z) R1(z)") == {"1", "2", "3"}


def test_a_transaction_that_only_leads_to_the_cycle_is_not_part_of_it():
    assert cycle("W1(a) R2(a) R2(x) W3(x) R3(y) W2(y)") == {"2", "3"}
    assert cycle("R2(x) W3(x) R3(y) W2(y) W3(a) R1(a)") == {"2", "3"}
