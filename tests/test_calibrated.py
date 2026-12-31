import numpy as np
import pytest

import usct.calibrated as calibrated
from usct.budget import evenly_spaced, sensors_compared
from usct.fwi import misfit, misfit_and_gradient
from usct.geometry import corners, ring_positions, water_map
from usct.scanner import THIGH
from usct.simulate import ricker_pulse, simulate

RING = np.stack(THIGH.ring(), axis=1).astype(float)
PAIRS = np.array([(i, j) for i in evenly_spaced(88, 11) for j in np.flatnonzero(sensors_compared(88, i))]).T


def true_extra(places):
    i, j = PAIRS
    return THIGH.dx * (np.linalg.norm(places[i] - places[j], axis=1) - np.linalg.norm(RING[i] - RING[j], axis=1))


def test_exact_distances_give_exact_places():
    places = RING + np.random.default_rng(0).normal(0, 1.5, RING.shape)  # about 1.3 mm off
    found = calibrated.find_places(*PAIRS, true_extra(places))
    assert calibrated.position_error(found, places.T) < 1e-6


def test_a_shift_or_turn_of_the_whole_ring_does_not_count_as_error():
    away = RING - THIGH.n // 2
    turned = RING + [2.0, -1.0] + 0.001 * np.stack([-away[:, 1], away[:, 0]], axis=1)
    assert calibrated.position_error(turned.T, RING.T) < 1e-9
    one_off = RING.copy()
    one_off[5, 0] += 1  # one sensor, 0.6 mm off
    assert calibrated.position_error(one_off.T, RING.T) == pytest.approx(0.6e-3 / np.sqrt(88), rel=0.03)


def test_early_and_late_pulses_become_distances():
    pulse = ricker_pulse(1000, THIGH.dt)
    perfect = np.tile(pulse, (11, 88, 1))
    late = np.tile(np.roll(pulse, 3), (11, 88, 1))  # 0.6 microseconds, so 0.9 mm
    sources, listeners, extra = calibrated.extra_distances(late, perfect)
    np.testing.assert_array_equal([sources, listeners], PAIRS)
    np.testing.assert_allclose(extra, 0.9e-3, rtol=1e-3)


def test_gradient_with_sensors_between_cells_matches_nudging_one_cell():
    # The same check, and the same 1% limit, as for sensors on cells.
    n, pulse = 80, ricker_pulse(300)
    rows, cols = ring_positions(n, n_sensors=16, radius=0.02)
    rng = np.random.default_rng(3)
    rows, cols, shares = corners(rows + rng.uniform(-1, 1, 16), cols + rng.uniform(-1, 1, 16))
    water, truth = water_map(n), water_map(n)
    truth[35:45, 35:45] = 1450

    def record(c):
        traces, _ = simulate(c, rows.ravel(), cols.ravel(), np.arange(4), pulse[:, None] * shares[0])
        return (traces.reshape(16, 4, -1) * shares[..., None]).sum(axis=1)

    measured = record(truth)
    J, gradient = misfit_and_gradient(water, measured, rows, cols, 0, pulse, shares=shares)
    assert J == pytest.approx(misfit(record(water), measured)[0])
    nudge = np.zeros_like(water)
    nudge[40, 42] = 1.0
    up, down = (misfit(record(water + s * nudge), measured)[0] for s in (1, -1))
    assert gradient[40, 42] == pytest.approx((up - down) / 2, rel=0.01)
