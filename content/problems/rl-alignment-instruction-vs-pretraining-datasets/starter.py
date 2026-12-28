import numpy as np


def build_pretraining_example(token_ids: list[int]) -> dict:
    """A text of which every word is learned."""
    ...


def build_chat_example(turns: list[tuple[str, list[int]]], eos_token_id: int) -> dict:
    """The turns of a chat in a row.

    Learned are those of the assistant, and the end sign after each of them.
    """
    ...


def build_instruction_example(
    prompt_ids: list[int], response_ids: list[int], eos_token_id: int
) -> dict:
    """A chat of one question and one answer."""
    ...


def fraction_of_tokens_supervised(example: dict) -> float:
    """Which part of the words is learned."""
    ...
