def count_weights(config: dict) -> dict[str, int]:
    """The weights in each part of a transformer: embeddings, attention, feed_forward,
    norms and output."""
    d, layers, hidden = config["width"], config["layers"], config["hidden"]
    keys = config["kv_heads"] * d // config["heads"]
    matrix = lambda a, b: a * b + (b if config["bias"] else 0)
    attention = matrix(d, d) + 2 * matrix(d, keys) + matrix(d, d)
    feed_forward = (2 if config["gated"] else 1) * matrix(d, hidden) + matrix(hidden, d)
    return {
        "embeddings": (config["vocab"] + config["places"]) * d,
        "attention": layers * attention,
        "feed_forward": layers * feed_forward,
        "norms": (2 * layers + 1) * d * (2 if config["bias"] else 1),
        "output": 0 if config["tied"] else config["vocab"] * d,
    }
