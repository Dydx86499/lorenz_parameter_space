"""Full Lyapunov spectra from the Lorenz variational equation."""

from dataclasses import dataclass
from math import ceil, isfinite

import numpy as np
from numpy.typing import ArrayLike, NDArray
from scipy.integrate import solve_ivp

from .lorenz import LorenzParameters, jacobian, lorenz_rhs


@dataclass(frozen=True)
class LyapunovSettings:
    measurement_time: float
    transient_time: float
    qr_interval: float
    method: str
    rtol: float
    atol: float
    max_step: float

    def __post_init__(self) -> None:
        for name in ("measurement_time", "qr_interval", "rtol", "atol", "max_step"):
            value = getattr(self, name)
            if not isfinite(value) or value <= 0:
                raise ValueError(f"{name} must be finite and positive")
        if not isfinite(self.transient_time) or self.transient_time < 0:
            raise ValueError("transient_time must be finite and nonnegative")
        if self.rtol < 100 * np.finfo(float).eps:
            raise ValueError("rtol is below the double-precision floor of solve_ivp")


@dataclass(frozen=True)
class LyapunovResult:
    time: NDArray
    log_stretches: NDArray
    final_state: NDArray
    transient_nfev: int
    measurement_nfev: int

    @property
    def ordered_spectrum(self) -> NDArray:
        rates = np.cumsum(self.log_stretches, axis=0) / self.time[:, None]
        return np.sort(rates, axis=1)[:, ::-1]


def _variational_rhs(t: float, combined: NDArray, params: LorenzParameters) -> NDArray:
    state = combined[:3]
    frame = combined[3:].reshape(3, 3)
    return np.concatenate((lorenz_rhs(t, state, params), (jacobian(state, params) @ frame).ravel()))


def _positive_qr(frame: NDArray) -> tuple[NDArray, NDArray]:
    q, r = np.linalg.qr(frame)
    diagonal = np.diag(r)
    magnitude = np.abs(diagonal)
    if not np.isfinite(magnitude).all() or (magnitude <= np.finfo(float).tiny).any():
        raise RuntimeError("QR produced a non-finite or vanishing stretch; shorten the QR interval")
    # Flip the same columns of Q and rows of R. The new diagonal is positive.
    return q * np.sign(diagonal), np.log(magnitude)


def _endpoints(duration: float, interval: float, start: float = 0.0) -> NDArray:
    """Build QR endpoints strictly within (start, duration], including a fractional last step."""
    offsets = interval * np.arange(1, ceil((duration - start) / interval))
    times = start + offsets
    return np.append(times[times < duration - 4 * np.spacing(duration)], duration)


def _advance(
    state: NDArray,
    frame: NDArray,
    duration: float,
    params: LorenzParameters,
    settings: LyapunovSettings,
) -> tuple[NDArray, NDArray, NDArray, int]:
    initial = np.concatenate((state, frame.ravel()))
    # Reset the local clock for each segment. The Lorenz system is autonomous.
    solution = solve_ivp(
        _variational_rhs,
        (0.0, duration),
        initial,
        args=(params,),
        method=settings.method,
        rtol=settings.rtol,
        atol=settings.atol,
        max_step=settings.max_step,
        t_eval=[duration],
    )
    if not solution.success:
        raise RuntimeError(f"variational integration failed: {solution.message}")
    final = solution.y[:, -1]
    if not np.isfinite(final).all():
        raise RuntimeError("non-finite state or tangent frame; shorten the QR interval")
    basis, log_stretch = _positive_qr(final[3:].reshape(3, 3))
    return final[:3], basis, log_stretch, solution.nfev


def calculate_spectrum(
    params: LorenzParameters,
    initial_state: ArrayLike,
    settings: LyapunovSettings,
    checkpoints: tuple[float, ...] = (),
) -> LyapunovResult:
    """Integrate the state and tangent frame with periodic QR resets.

    Checkpoints are elapsed measurement times after the transient. A fractional
    QR segment can end at a checkpoint or final time. Log stretches are stored
    in QR-column order, and only the cumulative rates are sorted for output.
    """
    state = np.asarray(initial_state, dtype=float)
    if state.shape != (3,) or not np.isfinite(state).all():
        raise ValueError("initial_state must contain three finite coordinates")
    if any(not 0 < time <= settings.measurement_time for time in checkpoints):
        raise ValueError("checkpoints must fall within the measurement interval")

    frame = np.eye(3)
    previous = 0.0
    transient_nfev = 0
    if settings.transient_time > 0:
        for t in _endpoints(settings.transient_time, settings.qr_interval):
            state, frame, _, nfev = _advance(state, frame, t - previous, params, settings)
            previous = t
            transient_nfev += nfev

    boundaries = [0.0, *sorted(set(checkpoints) | {settings.measurement_time})]
    time = np.concatenate([
        _endpoints(end, settings.qr_interval, start)
        for start, end in zip(boundaries[:-1], boundaries[1:])
    ])
    log_stretches = np.empty((len(time), 3))
    previous = 0.0
    measurement_nfev = 0
    for i, t in enumerate(time):
        state, frame, log_stretches[i], nfev = _advance(state, frame, t - previous, params, settings)
        previous = t
        measurement_nfev += nfev
    return LyapunovResult(time, log_stretches, state, transient_nfev, measurement_nfev)
