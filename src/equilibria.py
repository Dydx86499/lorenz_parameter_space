"""Exact equilibrium locations for the Lorenz system."""

from math import sqrt

import numpy as np
from numpy.typing import NDArray

from .lorenz import LorenzParameters


def equilibria(params: LorenzParameters) -> NDArray:
    """Return the origin and, when present, C+ and C- in that order."""
    if params.r <= 1:
        return np.zeros((1, 3))
    z = params.r - 1
    x = sqrt(params.b * z)
    return np.array([[0.0, 0.0, 0.0], [x, x, z], [-x, -x, z]])
