import numpy as np
import pytest

import usct.misplaced as misplaced
from usct import fwi, sweep
from usct.measure import finer, measure
from usct.scanner import THIGH, Scanner

TINY = Scanner(n=100, dx=0.6e-3, dt=0.2e-6, n_steps=300, n_sensors=4, radius=0.024)


def test_places_are_the_right_distance_from_the_ring():
    rows, cols = THIGH.ring()
    seen = []
    for name in misplaced.BODIES:
        for error in misplaced.ERRORS:
            down, right = misplaced.true_places(name, error)
            far = np.hypot(down - 2 * rows, right - 2 * cols) * finer(THIGH).dx
            np.testing.assert_allclose(far, error, rtol=1e-6)
            seen.append(np.arctan2(down - 2 * rows, right - 2 * cols))
    np.testing.assert_allclose(seen[0], seen[1], atol=1e-6)  # one leg, same directions
    assert np.abs(seen[0] - seen[3]).max() > 1  # another leg, other directions


def test_corner_shares_average_to_the_true_place():
    down, right = np.array([10.0, 10.25, 7.9]), np.array([5.0, 5.5, 3.1])
    rows, cols, shares = misplaced.corners(down, right)
    np.testing.assert_allclose(shares.sum(axis=1), 1)
    np.testing.assert_allclose((rows * shares).sum(axis=1), down)
    np.testing.assert_allclose((cols * shares).sum(axis=1), right)
    np.testing.assert_allclose(shares[0], [1, 0, 0, 0])


def test_no_error_gives_the_usual_scan():
    rows, cols = TINY.ring()
    body = finer(TINY).water()
    ours = misplaced.scan_between_cells(body, (2.0 * rows, 2.0 * cols), [0, 1], TINY)
    np.testing.assert_allclose(ours, measure(body, TINY, sources=[0, 1]), atol=1e-12)


@pytest.mark.parametrize("who", ["listener", "source"])
def test_moving_a_sensor_1_mm_away_delays_sound_by_two_thirds_of_a_microsecond(who):
    rows, cols = TINY.ring()  # sensors 0 and 2 face each other, left to right
    body, fine = finer(TINY).water(), finer(TINY)
    away = np.zeros(4)
    away[0 if who == "source" else 2] = (1 if who == "source" else -1) * 1e-3 / fine.dx
    home = misplaced.scan_between_cells(body, (2.0 * rows, 2.0 * cols), [0], TINY)[0, 2]
    far = misplaced.scan_between_cells(body, (2.0 * rows, 2.0 * cols + away), [0], TINY)[0, 2]
    t = np.arange(TINY.n_steps) * TINY.dt
    delays = np.linspace(0, 1.5e-6, 301)
    match = [np.corrcoef(np.interp(t - d, t, home), far)[0, 1] for d in delays]
    assert delays[np.argmax(match)] == pytest.approx(1e-3 / 1500, abs=0.03e-6)


def test_results_never_mix_and_restart_skips_finished(tmp_path, monkeypatch):
    monkeypatch.setattr(misplaced, "RESULT", str(tmp_path / "{}_{:.0f}.npz"))
    monkeypatch.setattr(misplaced, "BODIES", ("leg05",))
    monkeypatch.setattr(misplaced, "recording", lambda name, error: error)
    monkeypatch.setattr(misplaced, "report_scan", lambda *a: None)
    ran = []
    monkeypatch.setattr(misplaced, "run_fwi", lambda t, error: ran.append(error) or dict(history=[1.0]))
    misplaced.main()
    misplaced.main()
    assert ran == list(misplaced.ERRORS)
    monkeypatch.setattr(misplaced, "SEED", 99)
    with pytest.raises(ValueError, match="other settings"):
        misplaced.main()


def test_fwi_backs_off_when_a_speed_is_too_high_to_simulate(monkeypatch):
    tried = []

    def total(c, *a, **k):  # J falls as speeds rise, but nothing above 1800 m/s can be simulated
        tried.append(c.max())
        if c.max() > 1800:
            raise fwi.Unstable("too fast")
        return 2000 - c.max(), -np.ones_like(c)

    monkeypatch.setattr(fwi, "total_misfit_and_gradient", total)
    c, history = fwi.invert(np.full((3, 3), 1500.0), None, None, None, [0], None, True, n_updates=8, step=100.0)
    assert max(tried) > 1800 and 1700 < c.max() <= 1800
    assert all(np.diff(history) < 0)


def test_simulator_says_when_a_map_is_unstable():
    with pytest.raises(fwi.Unstable):
        fwi.simulate(np.full((20, 20), 1900.0), [5], [5], 0, np.zeros(3))
