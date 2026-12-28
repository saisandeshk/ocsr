def percentile(values: list[float], q: int) -> float:
    """The smallest of the values that at least q percent of them do not exceed.

    q: from 1 to 100.
    """
    place = (q * len(values) + 99) // 100  # rounded up, counted from 1
    return sorted(values)[place - 1]


def report(requests: list[tuple[float, list[float]]]) -> dict[str, float | None]:
    """Five numbers for a server: "ttft_p50", "ttft_p99", "gap_p50",
    "gap_p99" and "throughput".

    requests: pairs of the arrival and the times at which the tokens were
    written, in seconds.
    """
    firsts = [stamps[0] - arrival for arrival, stamps in requests]
    gaps = [b - a for _, stamps in requests for a, b in zip(stamps, stamps[1:])]
    tokens = sum(len(stamps) for _, stamps in requests)
    seconds = max(stamps[-1] for _, stamps in requests) - min(
        arrival for arrival, _ in requests
    )
    return {
        "ttft_p50": percentile(firsts, 50),
        "ttft_p99": percentile(firsts, 99),
        "gap_p50": percentile(gaps, 50) if gaps else None,
        "gap_p99": percentile(gaps, 99) if gaps else None,
        "throughput": tokens / seconds,
    }
