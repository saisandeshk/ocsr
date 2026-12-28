import numpy as np


def sae_forward(
    x: np.ndarray,
    W_enc: np.ndarray,
    b_enc: np.ndarray,
    W_dec: np.ndarray,
    b_dec: np.ndarray,
) -> tuple[np.ndarray, np.ndarray]:
    """The copy (N, d) and the features (N, m).

    x (N, d), W_enc (d, m), b_enc (m,), W_dec (m, d), b_dec (d,).
    """
    ...


def sae_loss(x: np.ndarray, x_hat: np.ndarray, f: np.ndarray, l1_coeff: float) -> float:
    """Squared error plus l1_coeff times the sum of the features,
    averaged over the examples."""
    ...


def unit_decoder(
    W_enc: np.ndarray, b_enc: np.ndarray, W_dec: np.ndarray
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """The same autoencoder with decoder rows of length 1.

    W_enc (d, m), b_enc (m,), W_dec (m, d).
    """
    ...
