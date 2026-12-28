import numpy as np
import pytest

from usct.geometry import ring_positions, water_map
from usct.simulate import laplacian, ricker_pulse, simulate

DX = 0.6e-3
DT = 0.2e-6


def peak_time(trace, dt=DT):
    """Peak time in seconds, refined by a parabola through the top 3 samples."""
    k = trace.argmax()
    left, top, right = trace[k - 1 : k + 2]
    return (k + 0.5 * (left - right) / (left - 2 * top + right)) * dt


def test_laplacian_of_constant_is_zero():
    p = np.full((20, 30), 7.0)
    np.testing.assert_allclose(laplacian(p, dx=0.6e-3)[1:-1, 1:-1], 0, atol=1e-12)


def test_laplacian_of_x2_plus_y2_is_four():
    dx = 0.6e-3
    y, x = np.mgrid[0:20, 0:30] * dx
    np.testing.assert_allclose(laplacian(x**2 + y**2, dx)[1:-1, 1:-1], 4, rtol=1e-9)


def test_speed_within_half_percent():
    rows = [165, 165, 165]
    cols = [32, 32 + 133, 32 + 266]
    traces, _ = simulate(water_map(), rows, cols, 0, ricker_pulse())
    extra_time = peak_time(traces[2]) - peak_time(traces[1])
    speed = 133 * DX / extra_time
    assert abs(speed - 1500) / 1500 < 0.005


def test_edge_echoes_under_three_percent():
    rows, cols = ring_positions()
    pulse = ricker_pulse()
    small, _ = simulate(water_map(330), rows, cols, 0, pulse)
    large, _ = simulate(water_map(660), rows + 165, cols + 165, 0, pulse)
    echo = np.abs(small - large).max(axis=1) / np.abs(large).max(axis=1)
    assert echo[1:].max() < 0.03


def test_reciprocity():
    rows, cols = [100, 210], [120, 250]
    pulse = ricker_pulse()
    forward, _ = simulate(water_map(), rows, cols, 0, pulse)
    backward, _ = simulate(water_map(), rows, cols, 1, pulse)
    a, b = forward[1], backward[0]
    assert np.abs(a - b).max() < 1e-6 * np.abs(a).max()


def test_unstable_dt_raises():
    dt_max = DX / (1500 * np.sqrt(2))
    rows, cols = ring_positions()
    with pytest.raises(ValueError):
        simulate(water_map(), rows, cols, 0, ricker_pulse(), dt=1.01 * dt_max)
