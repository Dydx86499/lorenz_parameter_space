"""The Lorenz vector field and its analytic derivatives."""

from dataclasses import dataclass
from math import isfinite

import numpy as np
from numpy.typing import ArrayLike, NDArray


@dataclass(frozen=True)
class LorenzParameters:
    sigma: float
    r: float
    b: float

    def __post_init__(self) -> None:
        if not all(map(isfinite, (self.sigma, self.r, self.b))):
            raise ValueError("Lorenz parameters must be finite")
        if self.sigma <= 0 or self.b <= 0 or self.r < 0:
            raise ValueError("sigma and b must be positive and r must be nonnegative")


def lorenz_rhs(_time: float, state: ArrayLike, params: LorenzParameters) -> NDArray:
    x, y, z = state
    return np.array(
        [params.sigma * (y - x), x * (params.r - z) - y, x * y - params.b * z]
    )


def jacobian(state: ArrayLike, params: LorenzParameters) -> NDArray:
    x, y, z = state
    return np.array(
        [
            [-params.sigma, params.sigma, 0.0],
            [params.r - z, -1.0, -x],
            [y, x, -params.b],
        ]
    )
