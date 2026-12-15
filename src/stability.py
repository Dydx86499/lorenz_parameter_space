"""Local stability of the Lorenz equilibria."""

import numpy as np
from numpy.typing import NDArray

from .equilibria import equilibria
from .lorenz import LorenzParameters, jacobian


def hopf_threshold(sigma: float, b: float) -> float:
    """Return the Hopf threshold for sigma > b + 1."""
    if sigma <= b + 1:
        raise ValueError("a finite Hopf threshold requires sigma > b + 1")
    return sigma * (sigma + b + 3) / (sigma - b - 1)


def equilibrium_eigenvalues(params: LorenzParameters) -> NDArray:
    """Return eigenvalues as rows in the order used by equilibria."""
    return np.array([np.linalg.eigvals(jacobian(state, params)) for state in equilibria(params)])
