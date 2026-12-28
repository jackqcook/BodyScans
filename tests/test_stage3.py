import numpy as np
import pytest

from usct.geometry import ring_positions, water_map
from usct.simulate import laplacian, laplacian4, ricker_pulse, simulate

DX = 0.6e-3


def test_laplacian4_is_exact_up_to_fourth_powers():
    y, x = np.mgrid[0:20, 0:30] * DX
    inner = slice(2, -2), slice(2, -2)
    np.testing.assert_allclose(laplacian4(np.full((20, 30), 7.0), DX)[inner], 0, atol=1e-6)
    np.testing.assert_allclose(laplacian4(x**2 + y**2, DX)[inner], 4, rtol=1e-9)
    exact = (12 * x**2 + 12 * y**2)[inner]
    np.testing.assert_allclose(laplacian4(x**4 + y**4, DX)[inner], exact, rtol=1e-6)


def test_laplacian4_beats_laplacian_on_a_wave():
    # 10 cells per wavelength. The exact answer is -k^2 * p.
    k = 2 * np.pi / (10 * DX)
    p = np.tile(np.sin(k * np.arange(60) * DX), (9, 1))
    exact = -(k**2) * p[4, 2:-2]
    old = np.abs(laplacian(p, DX)[4, 2:-2] - exact).max()
    new = np.abs(laplacian4(p, DX)[4, 2:-2] - exact).max()
    assert new < old / 10


def test_stability_limit_matches_laplacian4():
    rows, cols = ring_positions()
    dt_max = np.sqrt(3 / 8) * DX / 1500
    with pytest.raises(ValueError):
        simulate(water_map(), rows, cols, 0, ricker_pulse(), dt=1.01 * dt_max)
    # Just below the limit, the field must stay bounded.
    dt = 0.99 * dt_max
    traces, _ = simulate(water_map(), rows, cols, 0, ricker_pulse(700, dt), dt=dt)
    assert np.abs(traces).max() < 10
