from _load import load_solution

mod = load_solution(__file__)
run, stopping_times = mod.run, mod.stopping_times


def test_a_machine_that_stops_with_its_first_step():
    assert run("1RH0RA", 10) == (1, 1)
    assert run("0LH1RA", 10) == (1, 0)


def test_the_champion_with_two_states_by_hand():
    # A0: 1RB, B0: 1LA, A1: 1LB, B0: 1LA, A0: 1RB, B1: 1RH
    assert run("1RB1LB_1LA1RH", 100) == (6, 4)


def test_the_limit_is_included():
    assert run("1RB1LB_1LA1RH", 6) == (6, 4)
    assert run("1RB1LB_1LA1RH", 5) is None
    assert run("1RH0RA", 0) is None


def test_a_machine_that_never_stops():
    assert run("1RA1RH", 5000) is None  # to the right forever
    assert run("0RB0RB_0LA0LA", 5000) is None  # to and fro


def test_far_to_the_left_of_the_start():
    # Five cells to the left, writing a 1 in each, one state for each step.
    assert run("1LB1RH_1LC1RH_1LD1RH_1LE1RH_1LH1RH", 50) == (5, 5)
    # Back over what was written: B turns at the first 0 and A finds a 1.
    assert run("1LB1RH_0RA0RA", 50) == (3, 1)


def test_a_one_can_be_erased_again():
    # Writes a 1, steps off and back, erases it and stops.
    assert run("1RB0RH_0LA0LA", 50) == (3, 0)


def test_the_champions_with_three_and_four_states():
    assert run("1RB1RH_1LB0RC_1LC1LA", 1000) == (21, 5)
    assert run("1RB1LB_1LA0LC_1RH1LD_1RD0RA", 1000) == (107, 13)


def test_all_machines_with_one_state():
    # 8 * 8 tables. The entry for 0 has H in half of them. Otherwise the machine goes
    # on over empty cells forever.
    assert stopping_times(1, 10) == [0, 32] + [0] * 9


def test_all_machines_with_two_states():
    count = stopping_times(2, 12)
    # A third of the 12**4 tables stops at once, and none needs more than 6 steps.
    assert count[0] == 0 and count[1] == 12**4 // 3
    assert count[6] > 0 and count[7:] == [0] * 6
    # Two steps: A0 goes to B (one of 3), and B0 stops (one of 3).
    assert count[2] == 12**4 // 9


def test_a_short_limit_cuts_the_list():
    assert stopping_times(2, 2) == [0, 12**4 // 3, 12**4 // 9]
    assert len(stopping_times(1, 0)) == 1
