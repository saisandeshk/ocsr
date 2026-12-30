import numpy as np

from _load import load_solution

mod = load_solution(__file__)
to_grid, from_grid = mod.to_grid, mod.from_grid


def test_one_object_and_the_numbers_of_its_cell():
    # Center (70, 25) in an image of 100 with cells of 25: column 2.8, row 1.0.
    # Size 20 x 10.
    grid = to_grid(np.array([[60, 20, 80, 30]]), np.array([2]), S=4, C=3, size=100)
    assert grid.shape == (4, 4, 8)
    assert np.allclose(grid[1, 2], [0.8, 0.0, 0.2, 0.1, 1, 0, 0, 1])


def test_all_other_cells_stay_empty():
    grid = to_grid(np.array([[60, 20, 80, 30]]), np.array([0]), S=4, C=3, size=100)
    grid[1, 2] = 0
    assert not grid.any()
    assert not to_grid(np.zeros((0, 4)), np.zeros(0, int), 3, 2, 90).any()


def test_the_last_object_of_a_cell_replaces_the_others():
    boxes = np.array([[0, 0, 10, 10], [2, 2, 6, 6]])
    grid = to_grid(boxes, np.array([0, 1]), S=2, C=2, size=40)
    assert np.allclose(grid[0, 0], [0.2, 0.2, 0.1, 0.1, 1, 0, 1])


def test_a_center_on_the_edge_belongs_to_the_last_cell():
    grid = to_grid(np.array([[90, 40, 110, 60]]), np.array([0]), S=5, C=1, size=100)
    assert np.allclose(grid[2, 4], [1, 0.5, 0.2, 0.2, 1, 1])
    grid = to_grid(np.array([[40, 90, 60, 110]]), np.array([0]), S=5, C=1, size=100)
    assert np.allclose(grid[4, 2], [0.5, 1, 0.2, 0.2, 1, 1])


def test_there_and_back_again():
    boxes = np.array(
        [[3.0, 40.0, 33.0, 100.0], [70.0, 5.0, 90.0, 45.0], [66.0, 66.0, 100.0, 90.0]]
    )
    classes = np.array([3, 0, 1])
    got, c, s = from_grid(to_grid(boxes, classes, S=5, C=4, size=120), size=120)
    # Rows of the centers: 2, 1 and 3, so the second object comes first.
    assert (
        np.allclose(got, boxes[[1, 0, 2]])
        and c.tolist() == [0, 3, 1]
        and np.allclose(s, 1)
    )


def test_the_score_is_a_product_of_two_answers():
    grid = np.zeros((2, 2, 7))
    grid[0, 0, 4:] = 0.9, 0.2, 0.8  # 0.72
    grid[0, 1, 4:] = 0.4, 0.5, 0.5  # 0.2, too little
    grid[1, 0, 4:] = 0.5, 0.5, 0.5  # 0.25: enough, and the lower class
    boxes, classes, scores = from_grid(grid, 10)
    assert (
        classes.tolist() == [1, 0]
        and np.allclose(scores, [0.72, 0.25])
        and boxes.shape == (2, 4)
    )


def test_the_row_comes_from_y_and_the_column_from_x():
    grid = np.zeros((4, 4, 6))
    grid[3, 1] = 0.5, 0.25, 0.5, 0.25, 1, 1
    boxes, _, _ = from_grid(grid, 80)
    # Center x = 1.5 * 20 = 30, y = 3.25 * 20 = 65, size 40 x 20.
    assert np.allclose(boxes, [[10, 55, 50, 75]])


def test_nothing_found_keeps_the_shapes():
    boxes, classes, scores = from_grid(np.full((3, 3, 7), 0.4), 90)
    assert boxes.shape == (0, 4) and classes.shape == (0,) and scores.shape == (0,)
    assert len(from_grid(np.full((3, 3, 7), 0.4), 90, least=0.1)[0]) == 9


def test_the_arrays_stay_as_they_were():
    boxes, classes = np.array([[3.0, 4.0, 33.0, 10.0]]), np.array([1])
    grid = np.random.default_rng(0).random((3, 3, 7))
    before = boxes.copy(), classes.copy(), grid.copy()
    to_grid(boxes, classes, 3, 2, 60)
    from_grid(grid, 60)
    assert (
        np.array_equal(boxes, before[0])
        and np.array_equal(classes, before[1])
        and np.array_equal(grid, before[2])
    )
