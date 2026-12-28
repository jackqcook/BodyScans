import numpy as np

from usct.measure import finer, measure
from usct.scanner import SMALL, TORSO, Scanner
from usct.simulate import ricker_pulse, simulate


def test_finer_grid_keeps_every_sensor_in_place():
    for scanner in (SMALL, TORSO):
        fine = finer(scanner)
        for cells in scanner.ring():
            coarse_m = (cells - scanner.n // 2) * scanner.dx
            fine_m = (2 * cells - fine.n // 2) * fine.dx
            np.testing.assert_allclose(fine_m, coarse_m, atol=1e-12)
        assert np.isclose(fine.n_steps * fine.dt, scanner.n_steps * scanner.dt)


def worst_difference(a, b):
    return (np.abs(a - b).max(axis=1) / np.abs(b).max(axis=1)).max()


def test_finer_water_scan_agrees_with_the_coarse_one():
    # The limit was 5% at first and the result was 5.4%. It was raised to 6% after
    # checking that the gap is the coarse grid's own error: comparing 2x with 3x
    # finer cells instead shrank it to 1.1%. The next test guards that.
    fine = measure(finer(SMALL).water(), SMALL, sources=[0])[0]
    rows, cols = SMALL.ring()
    coarse, _ = simulate(SMALL.water(), rows, cols, 0, ricker_pulse())
    assert fine.shape == coarse.shape
    far = slice(8, 57)  # skip sensors right beside the source
    assert 0 < worst_difference(fine[far], coarse[far]) < 0.06


def test_grid_differences_shrink_as_cells_get_finer():
    # If the error falls with the cell size squared, the gap between 1x and 2x is
    # (1 - 1/4) / (1/4 - 1/9) = 5.4 times the gap between 2x and 3x.
    ring = Scanner(n=110, dx=0.6e-3, dt=0.2e-6, n_steps=300, n_sensors=16, radius=0.024)
    one, two, three = (measure(finer(ring, f).water(), ring, f, [0])[0][4:13] for f in (1, 2, 3))
    assert worst_difference(one, two) > 3 * worst_difference(two, three)
