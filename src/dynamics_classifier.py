"""Conservative finite-time labels from trajectory and tangent evidence."""

import numpy as np

from .equilibria import equilibria
from .lorenz import lorenz_rhs
from .stability import equilibrium_eigenvalues


def peak_recurrence(peaks, coordinate_scale, max_lag, repeats, threshold):
    """Compare full peak states and cycle times across repeated returns."""
    best_score = None
    for lag in range(1, min(max_lag, len(peaks) // (repeats + 1)) + 1):
        return_times = peaks[lag:, 0] - peaks[:-lag, 0]
        return_time = np.median(return_times)
        state_error = np.max(np.abs(peaks[lag:, 1:] - peaks[:-lag, 1:]) / coordinate_scale)
        # Returning close to the preceding peak can also describe a slowly
        # shrinking spiral. Compare like phases across the whole tail.
        end = len(peaks) - len(peaks) % lag
        long_term_error = np.max(np.abs(peaks[:lag, 1:] - peaks[end-lag:end, 1:]) / coordinate_scale)
        timing_error = np.max(np.abs(return_times / return_time - 1))
        score = float(max(state_error, long_term_error, timing_error))
        best_score = score if best_score is None else min(best_score, score)
        if score <= threshold:
            return lag, score, float(return_time)
    return None, best_score, None


def classify(params, evidence, settings, criteria):
    states = evidence["states"]
    sample_times = np.arange(len(states)) * settings.sample_interval
    tail_start = settings.transient + settings.measurement / 2
    tail = states[sample_times >= tail_start]
    peaks = evidence["peaks"]
    peaks = peaks[peaks[:, 0] >= tail_start]
    coordinate_span = np.ptp(tail, axis=0)
    span = float(coordinate_span.max())
    scale = np.maximum(coordinate_span, max(criteria["scale_fraction"] * span, criteria["scale_floor"]))
    log = evidence["log_stretches"]
    transient_intervals = round(settings.transient / settings.renormalization_interval)
    retained = log[transient_intervals:]
    segments = np.array_split(retained, criteria["lyapunov_blocks"])
    block_rates = [
        float(segment.mean() / settings.renormalization_interval) for segment in segments
    ]
    largest = float(retained.sum() / settings.measurement)
    branch_names = ("O", "C+", "C-")
    stationary = equilibria(params)
    closest = int(np.argmin(np.linalg.norm(stationary - states[-1], axis=1)))
    distances = np.linalg.norm(states - stationary[closest], axis=1)
    speeds = [
        np.linalg.norm(lorenz_rhs(0, state, params))
        for state in tail[np.linspace(0, len(tail) - 1, criteria["equilibrium_samples"], dtype=int)]
    ]
    residual = float(max(speeds))
    decay = float(equilibrium_eigenvalues(params)[closest].real.max())
    peak_variation = float(np.std(peaks[:, 3]) / scale[2]) if len(peaks) else None
    lag, recurrence, period = peak_recurrence(
        peaks, scale, criteria["period_max_peaks"], criteria["period_repeats"], criteria["period_score"]
    )
    row = {
        "lyapunov_max": largest,
        "lyapunov_blocks": block_rates,
        "early_lyapunov_first_10": float(log[:round(10 / settings.renormalization_interval)].mean()
                                        / settings.renormalization_interval),
        "equilibrium_distance": float(distances[-1]),
        "equilibrium_tail_max_distance": float(distances[sample_times >= tail_start].max()),
        "equilibrium_eigenvalue_max_real": decay,
        "tail_max_speed": residual,
        "trajectory_variance": float(np.var(tail, axis=0).sum()),
        "tail_coordinate_span": span,
        "transient_duration": None,
        "peak_count": len(peaks),
        "peak_variation": peak_variation,
        "periodicity_metric": recurrence,
        "period_peak_lag": lag,
        "period": period,
        "class_label": None,
        "classification_status": "UNRESOLVED",
        "attractor": None,
        "reason": "insufficient_recurrence_or_exponent_evidence",
    }
    if abs(params.r - 1) < 1e-12:
        row["reason"] = "nonhyperbolic_pitchfork"
        return row
    if (row["equilibrium_tail_max_distance"] <= criteria["equilibrium_distance"]
            and residual <= criteria["equilibrium_speed"]):
        if decay >= -criteria["equilibrium_decay"]:
            row["reason"] = "equilibrium_decay_too_weak"
            return row
        last_outside = np.flatnonzero(distances > criteria["equilibrium_distance"])
        capture = sample_times[last_outside[-1] + 1] if last_outside.size else 0.0
        row.update(class_label=0, classification_status="RESOLVED", attractor=branch_names[closest],
                   reason="stable_equilibrium_tail", transient_duration=float(capture))
    elif (lag is not None and span >= criteria["period_min_amplitude"]
          and abs(largest) <= criteria["neutral_exponent"]):
        row.update(class_label=1, classification_status="RESOLVED", attractor="periodic",
                   reason="repeated_full_peak_state_and_period")
    elif (lag is None and recurrence is not None and recurrence > criteria["chaos_score"]
          and len(peaks) >= criteria["chaos_min_peaks"] and peak_variation >= criteria["chaos_peak_variation"]
          and largest >= criteria["chaos_exponent"] and min(block_rates) >= criteria["chaos_block_min"]):
        row.update(class_label=2, classification_status="RESOLVED", attractor="chaotic",
                   reason="positive_exponent_in_all_blocks_and_no_recurrence")
    elif decay < 0 and row["equilibrium_distance"] < 0.1:
        row["reason"] = "slow_equilibrium_capture"
    elif lag is not None:
        row["reason"] = "recurrence_without_finite_amplitude_or_neutral_exponent"
    elif largest > 0:
        row["reason"] = "weak_or_inconsistent_positive_exponent"
    return row
