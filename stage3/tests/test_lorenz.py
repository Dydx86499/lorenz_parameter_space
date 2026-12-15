import numpy as np

from src.lorenz import LorenzParameters, jacobian, lorenz_rhs


def test_vector_field_values_and_symmetry():
    params = LorenzParameters(10, 28, 8 / 3)
    state = np.array([1.0, 2.0, 3.0])
    symmetry = np.array([-1.0, -1.0, 1.0])
    rhs = lorenz_rhs(0.0, state, params)
    np.testing.assert_allclose(rhs, [10.0, 23.0, -6.0])
    np.testing.assert_allclose(lorenz_rhs(0.0, symmetry * state, params), symmetry * rhs)


def test_jacobian_against_centered_finite_difference_and_trace():
    params = LorenzParameters(7, 32, 8 / 3)
    state = np.array([1.0, -2.0, 3.0])
    step = 1e-5
    numerical = np.column_stack([
        (lorenz_rhs(0.0, state + delta, params) - lorenz_rhs(0.0, state - delta, params))
        / (2 * step)
        for delta in step * np.eye(3)
    ])
    analytic = jacobian(state, params)
    np.testing.assert_allclose(analytic, numerical, atol=1e-9, rtol=1e-9)
    np.testing.assert_allclose(np.trace(analytic), -(params.sigma + 1 + params.b))
