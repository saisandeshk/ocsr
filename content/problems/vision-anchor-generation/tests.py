import numpy as np

from _load import load_solution

mod = load_solution(__file__)
generate_anchors, lies_inside = mod.generate_anchors, mod.lies_inside


def sides(boxes):
    return boxes[:, 2] - boxes[:, 0], boxes[:, 3] - boxes[:, 1]


def test_one_square_in_one_cell():
    assert np.allclose(generate_anchors(1, 1, 10, [4], [1.0]), [[3, 3, 7, 7]])


def test_the_ratio_is_height_to_width():
    w, h = sides(generate_anchors(1, 1, 16, [8], [4.0, 0.25]))
    assert np.allclose(w, [4, 16]) and np.allclose(h, [16, 4])


def test_every_ratio_has_the_same_area():
    w, h = sides(generate_anchors(2, 3, 8, [10, 30], [0.3, 1.0, 2.5]))
    assert np.allclose((w * h).reshape(-1, 2, 3), [[[100] * 3, [900] * 3]])


def test_the_centers_go_along_the_first_row_and_then_the_second():
    boxes = generate_anchors(2, 3, 10, [4], [1.0])
    x, y = (boxes[:, 0] + boxes[:, 2]) / 2, (boxes[:, 1] + boxes[:, 3]) / 2
    assert np.allclose(x, [5, 15, 25, 5, 15, 25]) and np.allclose(
        y, [5, 5, 5, 15, 15, 15]
    )


def test_in_each_cell_scale_by_scale_and_ratio_by_ratio():
    fh, fw, stride, scales, ratios = 2, 3, 7.0, [5, 11], [0.5, 1.0, 3.0]
    want = []
    for i in range(fh):
        for j in range(fw):
            for s in scales:
                for r in ratios:
                    w = (s * s / r) ** 0.5
                    h = r * w
                    x, y = (j + 0.5) * stride, (i + 0.5) * stride
                    want.append([x - w / 2, y - h / 2, x + w / 2, y + h / 2])
    got = generate_anchors(fh, fw, stride, scales, ratios)
    assert got.shape == (36, 4) and np.allclose(got, want)


def test_large_anchors_reach_out_of_the_image_and_stay():
    assert np.allclose(generate_anchors(1, 1, 10, [30], [1.0]), [[-10, -10, 20, 20]])


def test_inside_means_with_all_four_edges():
    boxes = np.array(
        [
            [0, 0, 8, 5],
            [-1, 0, 4, 4],
            [0, -1, 4, 4],
            [5, 0, 9, 4],
            [0, 2, 4, 6],
            [2, 2, 3, 3],
        ],
        float,
    )
    assert lies_inside(boxes, height=5, width=8).tolist() == [
        True,
        False,
        False,
        False,
        False,
        True,
    ]


def test_height_and_width_are_not_mixed_up():
    boxes = np.array([[0.0, 0.0, 9.0, 2.0], [0.0, 0.0, 2.0, 9.0]])
    assert lies_inside(boxes, 3, 10).tolist() == [True, False] and lies_inside(
        boxes, 10, 3
    ).tolist() == [False, True]


def test_a_finer_map_has_smaller_steps_and_the_same_shapes():
    fine, coarse = (
        generate_anchors(8, 8, 4, [6], [2.0]),
        generate_anchors(4, 4, 8, [6], [2.0]),
    )
    assert len(fine) == 4 * len(coarse)
    assert np.allclose(sides(fine)[0][0], sides(coarse)[0]) and np.allclose(
        sides(fine)[1][0], sides(coarse)[1]
    )
