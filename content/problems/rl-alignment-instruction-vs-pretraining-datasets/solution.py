import numpy as np


def build_pretraining_example(token_ids: list[int]) -> dict:
    """A text of which every word is learned."""
    return {
        "input_ids": np.array(token_ids, dtype=int),
        "loss_mask": np.ones(len(token_ids), dtype=bool),
    }


def build_chat_example(turns: list[tuple[str, list[int]]], eos_token_id: int) -> dict:
    """The turns of a chat in a row.

    Learned are those of the assistant, and the end sign after each of them.
    """
    ids, mask = [], []
    for role, words in turns:
        if role not in ("user", "system", "assistant"):
            raise ValueError(f"nobody knows who {role!r} is")
        learned = role == "assistant"
        words = [*words, eos_token_id] if learned else words
        ids += words
        mask += [learned] * len(words)
    return {
        "input_ids": np.array(ids, dtype=int),
        "loss_mask": np.array(mask, dtype=bool),
    }


def build_instruction_example(
    prompt_ids: list[int], response_ids: list[int], eos_token_id: int
) -> dict:
    """A chat of one question and one answer."""
    return build_chat_example(
        [("user", prompt_ids), ("assistant", response_ids)], eos_token_id
    )


def fraction_of_tokens_supervised(example: dict) -> float:
    """Which part of the words is learned."""
    return float(example["loss_mask"].mean())
