import numpy as np
import pytest

from src.lorenz import LorenzParameters
from src.lyapunov import LyapunovSettings, _positive_qr, calculate_spectrum
from src.stability import equilibrium_eigenvalues


def test_qr_canonicalizes_signs_without_changing_stretches():
    matrix = np.array([[-2.0, 1.0, 3.0], [0.0, 3.0, 5.0], [0.0, 0.0, -4.0]])
    basis, log_stretch = _positive_qr(matrix)
    np.testing.assert_allclose(basis.T @ basis, np.eye(3))
    triangular = basis.T @ matrix
    np.testing.assert_allclose(np.diag(triangular), [2, 3, 4])
    np.testing.assert_allclose(basis @ triangular, matrix)
    np.testing.assert_allclose(log_stretch, np.log([2, 3, 4]))


def test_singular_qr_segment_is_rejected():
    with pytest.raises(RuntimeError, match="vanishing stretch"):
        _positive_qr(np.diag([1.0, 0.0, 1.0]))


def test_spectrum_matches_linearized_origin_even_when_qr_columns_are_unordered():
    params = LorenzParameters(10.0, 0.5, 8 / 3)
    settings = LyapunovSettings(1.13, 5.07, 0.2, "DOP853", 1e-11, 1e-13, 0.05)
    result = calculate_spectrum(params, [0, 0, 0], settings)
    rates = np.sort(equilibrium_eigenvalues(params)[0].real)[::-1]
    np.testing.assert_allclose(result.ordered_spectrum[-1], rates, atol=1e-9, rtol=0)
    assert (result.ordered_spectrum[-1] < 0).all()
    unsorted = result.log_stretches.sum(axis=0) / result.time[-1]
    assert unsorted[1] < unsorted[2]
    assert result.transient_nfev > 0


def test_nonstationary_divergence_uses_only_post_transient_time_and_fractional_segments():
    params = LorenzParameters(10.0, 28.0, 8 / 3)
    settings = LyapunovSettings(1.31, 0.37, 0.2, "DOP853", 1e-11, 1e-13, 0.03)
    result = calculate_spectrum(params, [1, 1, 1], settings, checkpoints=(0.51, 1.0))
    np.testing.assert_allclose(result.time, [0.2, 0.4, 0.51, 0.71, 0.91, 1, 1.2, 1.31])
    assert 0.51 in result.time and result.time[-1] == 1.31
    assert not np.allclose(result.final_state, [1, 1, 1])
    divergence = -(params.sigma + 1 + params.b)
    durations = np.diff(result.time, prepend=0)
    np.testing.assert_allclose(result.log_stretches.sum(axis=1), durations * divergence, atol=1e-9)
    np.testing.assert_allclose(result.ordered_spectrum.sum(axis=1), divergence, atol=1e-9)


def test_zero_transient_and_shorter_than_one_qr_step():
    params = LorenzParameters(10.0, 0.0, 8 / 3)
    settings = LyapunovSettings(0.03, 0.0, 0.2, "DOP853", 1e-11, 1e-13, 0.05)
    result = calculate_spectrum(params, [0, 0, 0], settings)
    assert result.transient_nfev == 0
    np.testing.assert_array_equal(result.time, [settings.measurement_time])
    np.testing.assert_allclose(result.ordered_spectrum[0], [-1.0, -8 / 3, -10.0], atol=1e-9)


def test_checkpoint_after_measurement_is_rejected():
    params = LorenzParameters(10.0, 28.0, 8 / 3)
    settings = LyapunovSettings(1.0, 0.0, 0.2, "DOP853", 1e-10, 1e-12, 0.05)
    with pytest.raises(ValueError, match="checkpoints"):
        calculate_spectrum(params, [1, 1, 1], settings, checkpoints=(1.01,))
