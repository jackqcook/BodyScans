import numpy as np

from usct.bodies import BONE_SPEED, FAT_SPEED, MUSCLE_SPEED, abdomen_map
from usct.scanner import TORSO
from usct.simulate import ricker_pulse, simulate

PULSE = ricker_pulse(TORSO.n_steps, TORSO.dt)


def peak_time(trace):
    k = trace.argmax()
    left, top, right = trace[k - 1 : k + 2]
    return (k + 0.5 * (left - right) / (left - 2 * top + right)) * TORSO.dt


def test_torso_ring_fits_and_is_70_cm():
    rows, cols = TORSO.ring()
    assert np.isclose((cols[0] - cols[128]) * TORSO.dx, 0.7, rtol=1e-12)
    assert min(rows.min(), cols.min()) >= 0 and max(rows.max(), cols.max()) < TORSO.n
    assert len(set(zip(rows, cols))) == 256


def test_abdomen_fits_inside_the_ring_and_dt_is_stable_with_bone():
    body = abdomen_map(TORSO.water(), TORSO.dx)
    rows, cols = np.nonzero(body != 1500)
    center = TORSO.n // 2
    assert np.hypot(rows - center, cols - center).max() * TORSO.dx < TORSO.radius - 0.1
    area = len(rows) * TORSO.dx**2
    assert abs(area / (np.pi * 0.18 * 0.13) - 1) < 0.01
    assert {FAT_SPEED, MUSCLE_SPEED, BONE_SPEED} <= set(np.unique(body))
    assert TORSO.dt < np.sqrt(3 / 8) * TORSO.dx / body.max()


def test_torso_speed_within_half_percent():
    cols = [12, 12 + 280, 12 + 560]
    traces, _ = simulate(TORSO.water(), [292] * 3, cols, 0, PULSE, TORSO.dx, TORSO.dt)
    speed = 280 * TORSO.dx / (peak_time(traces[2]) - peak_time(traces[1]))
    assert abs(speed - 1500) / 1500 < 0.005


def test_torso_edge_echoes_under_three_percent():
    rows, cols = TORSO.ring()
    extra = 250
    small, _ = simulate(TORSO.water(), rows, cols, 0, PULSE, TORSO.dx, TORSO.dt)
    wide = np.full((TORSO.n + 2 * extra,) * 2, 1500.0)
    large, _ = simulate(wide, rows + extra, cols + extra, 0, PULSE, TORSO.dx, TORSO.dt)
    echo = np.abs(small - large).max(axis=1) / np.abs(large).max(axis=1)
    assert echo[1:].max() < 0.03
