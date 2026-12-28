def number_rows(groups: list, values: list) -> tuple[list[int], list[int], list[int]]:
    """ROW_NUMBER, RANK and DENSE_RANK of each row in its group,
    the largest value first.

    groups, values: n entries each.
    Returns three lists with n integers, in the order of the rows.
    """
    n = len(values)
    row_number, rank, dense_rank = [0] * n, [0] * n, [0] * n
    last: dict = {}  # group -> the row that was numbered last
    for i in sorted(range(n), key=values.__getitem__, reverse=True):
        before = last.get(groups[i])
        if before is None:
            row_number[i] = rank[i] = dense_rank[i] = 1
        else:
            same = values[i] == values[before]
            row_number[i] = row_number[before] + 1
            rank[i] = rank[before] if same else row_number[i]
            dense_rank[i] = dense_rank[before] + (not same)
        last[groups[i]] = i
    return row_number, rank, dense_rank
