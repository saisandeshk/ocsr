def percentile(values: list[float], q: int) -> float:
    """The smallest of the values that at least q percent of them do not exceed.

    q: from 1 to 100.
    """
    ...


def report(requests: list[tuple[float, list[float]]]) -> dict[str, float | None]:
    """Five numbers for a server: "ttft_p50", "ttft_p99", "gap_p50",
    "gap_p99" and "throughput".

    requests: pairs of the arrival and the times at which the tokens were
    written, in seconds.
    """
    ...
