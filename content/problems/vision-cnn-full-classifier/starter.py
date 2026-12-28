import numpy as np

from _load import load_solution

stack_cnn_blocks = load_solution("vision-cnn-stack-blocks").stack_cnn_blocks
flatten = load_solution("vision-cnn-flatten").flatten
linear_forward = load_solution("dl-training-linear-forward").linear_forward
softmax_forward = load_solution("dl-activation-softmax").softmax_forward


def full_cnn_classifier(
    images: np.ndarray,
    kernels: list[np.ndarray],
    fc_weight: np.ndarray,
    fc_bias: np.ndarray,
    labels: np.ndarray | None = None,
    pool_size: int = 2,
) -> np.ndarray | tuple[np.ndarray, float]:
    """The probabilities (N, classes) for a batch of images,
    and with labels also the mean cross-entropy.

    images: (N, C, H, W). kernels: one (F, C, k, k) for each block.
    fc_weight: (classes, features).
    fc_bias: (classes,). labels: (N,), whole numbers.
    """
    ...
