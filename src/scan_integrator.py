"""Fixed-step RK4 state and Benettin tangent integration for parameter sweeps."""

from collections import namedtuple
from dataclasses import dataclass
from math import isclose

import numpy as np
from numba import njit

from .lorenz import LorenzParameters, jacobian, lorenz_rhs

_Parameters = namedtuple("_Parameters", "sigma r b")
_rhs = njit(lorenz_rhs, inline="always")
_jacobian = njit(jacobian, inline="always")


@dataclass(frozen=True)
class ScanSettings:
    step: float
    transient: float
    measurement: float
    sample_interval: float
    renormalization_interval: float

    def __post_init__(self):
        for name in ("transient", "measurement", "sample_interval", "renormalization_interval"):
            value = getattr(self, name)
            if not np.isfinite(value) or value <= 0 or not np.isfinite(self.step) or self.step <= 0:
                raise ValueError("scan times and step must be finite and positive")
            if round(value / self.step) < 1 or not isclose(value / self.step, round(value / self.step)):
                raise ValueError(f"{name} must be an integer multiple of the integration step")
        for interval in (self.sample_interval, self.renormalization_interval):
            if not all(isclose(time / interval, round(time / interval))
                       for time in (self.transient, self.measurement)):
                raise ValueError("transient and measurement must contain whole recording intervals")


@njit(inline="always")
def _tangent(state, direction, params):
    jac = _jacobian(state, params)
    product = np.empty(3)
    for i in range(3):
        product[i] = jac[i, 0] * direction[0] + jac[i, 1] * direction[1] + jac[i, 2] * direction[2]
    return product


@njit(inline="always")
def _hermite_peak(before, after, left_rhs, right_rhs, step):
    # Cubic Hermite coefficients on the normalized interval s in [0, 1].
    a = 2 * (before - after) + step * (left_rhs + right_rhs)
    b = 3 * (after - before) - step * (2 * left_rhs + right_rhs)
    c = step * left_rhs
    left = 0.0
    right = 1.0
    for _ in range(20):
        s = (left + right) / 2
        if (3 * a[2] * s + 2 * b[2]) * s + c[2] > 0:
            left = s
        else:
            right = s
    s = (left + right) / 2
    return s, ((a * s + b) * s + c) * s + before


@njit
def _integrate(initial, params, step, n, sample_stride, normalize_stride):
    states = np.empty((n // sample_stride + 1, 3))
    logs = np.empty(n // normalize_stride)
    peaks = []
    state = initial.copy()
    direction = np.ones(3) / np.sqrt(3.0)
    states[0] = state
    k1 = _rhs(0., state, params)

    for i in range(1, n + 1):
        v1 = _tangent(state, direction, params)
        mid = state + (step / 2) * k1
        mid_direction = direction + (step / 2) * v1
        k2 = _rhs(0., mid, params)
        v2 = _tangent(mid, mid_direction, params)

        mid = state + (step / 2) * k2
        mid_direction = direction + (step / 2) * v2
        k3 = _rhs(0., mid, params)
        v3 = _tangent(mid, mid_direction, params)

        end = state + step * k3
        end_direction = direction + step * v3
        k4 = _rhs(0., end, params)
        v4 = _tangent(end, end_direction, params)

        new_state = state + (step / 6) * (k1 + 2 * k2 + 2 * k3 + k4)
        direction = direction + (step / 6) * (v1 + 2 * v2 + 2 * v3 + v4)
        new_rhs = _rhs(0., new_state, params)
        if k1[2] > 0 and new_rhs[2] <= 0:
            fraction, event = _hermite_peak(state, new_state, k1, new_rhs, step)
            peaks.append(((i - 1 + fraction) * step, event[0], event[1], event[2]))
        state = new_state
        k1 = new_rhs
        if i % sample_stride == 0:
            states[i // sample_stride] = state
        if i % normalize_stride == 0:
            norm = np.sqrt(np.sum(direction * direction))
            if not np.isfinite(norm) or norm <= np.finfo(np.float64).tiny:
                raise ValueError("invalid Benettin tangent norm")
            logs[i // normalize_stride - 1] = np.log(norm)
            direction /= norm
    return states, logs, peaks


def integrate_scan(params: LorenzParameters, initial, settings: ScanSettings) -> dict:
    initial = np.asarray(initial, dtype=np.float64)
    if initial.shape != (3,) or not np.isfinite(initial).all():
        raise ValueError("initial state must contain exactly three finite coordinates")
    states, logs, peaks = _integrate(
        initial, _Parameters(params.sigma, params.r, params.b), settings.step,
        round((settings.transient + settings.measurement) / settings.step),
        round(settings.sample_interval / settings.step),
        round(settings.renormalization_interval / settings.step),
    )
    if not np.isfinite(states).all():
        raise ValueError("non-finite RK4 trajectory")
    return {"states": states, "log_stretches": logs, "peaks": np.asarray(peaks).reshape(-1, 4)}
