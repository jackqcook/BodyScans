import numpy as np
import pytest

from usct.fwi import invert, misfit, misfit_and_gradient
from usct.geometry import add_disk
from usct.scanner import Scanner
from usct.simulate import ricker_pulse, simulate

# A 4.8 cm ring keeps these fast. The truth is a fat disk; the guess is water.
RING = Scanner(n=110, dx=0.6e-3, dt=0.2e-6, n_steps=350, n_sensors=16, radius=0.024)
ROWS, COLS = RING.ring()
PULSE = ricker_pulse(RING.n_steps)
WATER = RING.water()
TRUTH = add_disk(WATER, 0.01, 1450.0)


def record(c):
    return simulate(c, ROWS, COLS, 0, PULSE)[0]


@pytest.fixture(scope="module")
def shot():
    measured = record(TRUTH)
    return measured, *misfit_and_gradient(WATER, measured, ROWS, COLS, 0, PULSE)


def test_misfit_by_hand():
    J, dJ = misfit(np.array([[1.0, 5.0]]), np.array([[3.0, 4.0]]))
    assert J == 2.5  # half of (-2)^2 + 1^2
    np.testing.assert_array_equal(dJ, [[-2.0, 1.0]])


def test_misfit_ignores_sensors_that_are_switched_off():
    J, dJ = misfit(np.array([[1.0], [5.0]]), np.zeros((2, 1)), np.array([True, False]))
    assert J == 0.5
    np.testing.assert_array_equal(dJ, [[1.0], [0.0]])


def test_no_mismatch_means_no_change():
    J, gradient = misfit_and_gradient(TRUTH, record(TRUTH), ROWS, COLS, 0, PULSE)
    assert J == 0
    assert (gradient == 0).all()


@pytest.mark.parametrize("row, col", [
    (55, 55),  # center of the disk
    (65, 48),  # inside the disk, off center
    (55, 80),  # water, between the source and the disk
    (30, 70),  # water, off to the side
    (55, 12),  # just outside the ring, behind the far sensor
])
def test_gradient_matches_nudging_one_cell(shot, row, col):
    # The 1% limit comes from step3.md, set before any code was written.
    measured, _, gradient = shot
    nudge = np.zeros_like(WATER)
    nudge[row, col] = 1.0  # m/s
    up, down = (misfit(record(WATER + s * nudge), measured)[0] for s in (1, -1))
    slope = (up - down) / 2
    print(f"cell ({row}, {col}): nudged {slope:.6e}, gradient {gradient[row, col]:.6e}")
    assert gradient[row, col] == pytest.approx(slope, rel=0.01)


def test_small_step_downhill_lowers_the_misfit(shot):
    measured, J, gradient = shot
    step = -gradient / np.abs(gradient).max()  # at most 1 m/s in any cell
    assert misfit(record(WATER + step), measured)[0] < J


def test_invert_recovers_a_small_disk():
    # Four shots and a weaker disk. Limits set before running: J falls by 95%, the
    # disk's middle is within 10 m/s, and cells that may not change stay water.
    truth = add_disk(WATER, 0.008, 1470.0)
    sources = [0, 4, 8, 12]
    data = [simulate(truth, ROWS, COLS, s, PULSE)[0] for s in sources]
    allowed = add_disk(WATER, 0.018, 0.0) == 0
    found, history = invert(WATER, data, ROWS, COLS, sources, PULSE, allowed, n_updates=8, workers=4)
    assert all(b < a for a, b in zip(history, history[1:]))
    assert history[-1] < 0.05 * history[0]
    core = add_disk(WATER, 0.005, 0.0) == 0
    assert abs(found[core].mean() - 1470) < 10
    assert (found[~allowed] == 1500).all()
