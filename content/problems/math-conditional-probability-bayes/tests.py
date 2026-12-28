import numpy as np

from _load import load_solution

_module = load_solution(__file__)
joint_table = _module.joint_table
marginal_x = _module.marginal_x
marginal_y = _module.marginal_y
conditional_x_given_y = _module.conditional_x_given_y

JOINT = np.array([[0.1, 0.2, 0.0], [0.3, 0.1, 0.3]])


def test_the_table_by_hand():
    got = joint_table(
        np.array([0.25, 0.75]), np.array([[0.4, 0.6, 0.0], [0.2, 0.2, 0.6]])
    )
    assert np.allclose(got, [[0.1, 0.15, 0], [0.15, 0.15, 0.45]])


def test_a_square_table_weighs_the_rows():
    got = joint_table(np.array([0.9, 0.1]), np.array([[0.5, 0.5], [1.0, 0.0]]))
    assert np.allclose(got, [[0.45, 0.45], [0.1, 0]])


def test_each_variable_alone():
    assert np.allclose(marginal_x(JOINT), [0.3, 0.7])
    assert np.allclose(marginal_y(JOINT), [0.4, 0.3, 0.3])


def test_one_column_is_made_to_add_up_to_one():
    assert np.allclose(conditional_x_given_y(JOINT, 0), [0.25, 0.75])
    assert np.allclose(conditional_x_given_y(JOINT, 1), [2 / 3, 1 / 3])
    assert np.allclose(conditional_x_given_y(JOINT, 2), [0, 1])


def test_the_table_leads_back_to_the_shares():
    rng = np.random.default_rng(0)
    p_x = rng.dirichlet(np.ones(4))
    y_given_x = rng.dirichlet(np.ones(3), size=4)
    joint = joint_table(p_x, y_given_x)
    assert (
        joint.shape == (4, 3)
        and np.isclose(joint.sum(), 1)
        and np.allclose(marginal_x(joint), p_x)
    )


def test_agrees_with_counting_a_million_parts():
    joint = joint_table(
        np.array([0.5, 0.3, 0.2]), np.array([[0.99, 0.01], [0.97, 0.03], [0.9, 0.1]])
    )
    faulty = np.array([5000, 9000, 20_000])
    assert np.allclose(conditional_x_given_y(joint, 1), faulty / 34_000)


def test_a_rare_value_changes_nothing_about_the_rule():
    joint = np.array([[1e-12, 0.5], [3e-12, 0.5 - 4e-12]])
    assert np.allclose(conditional_x_given_y(joint, 0), [0.25, 0.75])


def test_the_inputs_stay_as_they_were():
    joint, p_x, y_given_x = JOINT.copy(), np.array([0.5, 0.5]), np.eye(2)
    conditional_x_given_y(joint, 0)
    joint_table(p_x, y_given_x)
    assert (
        np.array_equal(joint, JOINT)
        and p_x.tolist() == [0.5, 0.5]
        and np.array_equal(y_given_x, np.eye(2))
    )
