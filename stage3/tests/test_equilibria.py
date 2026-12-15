import numpy as np
import pytest

from src.equilibria import equilibria
from src.lorenz import LorenzParameters, lorenz_rhs
from src.stability import equilibrium_eigenvalues, hopf_threshold


@pytest.mark.parametrize(("r", "count"), [(0.0, 1), (0.5, 1), (1.0, 1), (10.0, 3)])
def test_equilibrium_count_and_residual(r, count):
    params = LorenzParameters(10, r, 8 / 3)
    points = equilibria(params)
    assert points.shape == (count, 3)
    for point in points:
        np.testing.assert_allclose(lorenz_rhs(0.0, point, params), 0.0, atol=1e-12)
    if count == 3:
        np.testing.assert_allclose(points[1], [np.sqrt(params.b * (r - 1))] * 2 + [r - 1])
        np.testing.assert_allclose(points[2], points[1] * [-1, -1, 1])


def test_linear_stability_across_pitchfork_and_hopf_thresholds():
    sigma, b = 10, 8 / 3
    assert np.max(equilibrium_eigenvalues(LorenzParameters(sigma, 0.5, b))[0].real) < 0
    at_pitchfork = equilibrium_eigenvalues(LorenzParameters(sigma, 1, b))[0]
    assert at_pitchfork.real.max() == pytest.approx(0, abs=1e-12)
    assert np.max(equilibrium_eigenvalues(LorenzParameters(sigma, 1.5, b))[0].real) > 0
    critical = hopf_threshold(sigma, b)
    assert critical == pytest.approx(470 / 19)

    for offset in (-0.1, 0.1):
        eigenvalues = equilibrium_eigenvalues(LorenzParameters(sigma, critical + offset, b))
        assert np.all(eigenvalues[1:].real.max(axis=1) * offset > 0)

    eigenvalues = equilibrium_eigenvalues(LorenzParameters(sigma, critical, b))[1]
    omega = np.sqrt(b * (sigma + critical))
    expected = [-(sigma + b + 1), -1j * omega, 1j * omega]
    np.testing.assert_allclose(
        eigenvalues[np.argsort(eigenvalues.imag)], np.asarray(expected)[[1, 0, 2]], atol=1e-12
    )
