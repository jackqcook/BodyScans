import numpy as np
import pytest

import usct.moved as moved
from usct import sweep
from usct.bodies import FAT_SPEED, MUSCLE_SPEED
from usct.compare import offsets
from usct.ct import FOLDER
from usct.measure import finer
from usct.scanner import THIGH

FINE = finer(THIGH)
AWAY = offsets(FINE.n, FINE.dx)
HAVE_CT = (FOLDER / "cvf2020f.png").exists()


def test_not_moving_changes_nothing():
    leg = sweep.true_map("leg09")
    np.testing.assert_array_equal(moved.move(leg, 0, 0, 0), leg)


def test_move_goes_the_right_way():
    spot = np.full((FINE.n, FINE.n), 1500.0)
    spot[np.hypot(AWAY[:, None], AWAY[None, :] - 0.05) < 3e-3] = FAT_SPEED  # 50 mm to the right

    def middle(body):
        rows, cols = np.nonzero(body == FAT_SPEED)
        return AWAY[rows].mean(), AWAY[cols].mean()

    assert middle(moved.move(spot, 0.004, -0.003, 0)) == pytest.approx((0.004, 0.047), abs=2e-4)
    # Rows count downward, so a positive turn takes right toward down.
    assert middle(moved.move(spot, 0, 0, 90)) == pytest.approx((0.05, 0), abs=2e-4)
    # It turns first and shifts second.
    assert middle(moved.move(spot, 0.004, 0, 90)) == pytest.approx((0.054, 0), abs=2e-4)


@pytest.mark.parametrize("name", moved.BODIES)
def test_moved_legs_fit_and_keep_their_areas(name):
    if name in sweep.CT_LEGS and not HAVE_CT:
        pytest.skip("the CT slices are not in git")
    home = sweep.true_map(name)
    r = np.hypot(AWAY[:, None], AWAY[None, :])
    for visit in moved.VISITS:
        down, right, turn = moved.position(name, visit)
        assert np.hypot(down, right) <= moved.MAX_SHIFT and abs(turn) <= moved.MAX_TURN
        body = moved.moved_map(name, visit)
        assert r[body != 1500].max() < moved.CLEAR - 2e-3
        for speed in (FAT_SPEED, MUSCLE_SPEED):
            assert (body == speed).sum() == pytest.approx((home == speed).sum(), rel=2e-3)


def test_every_visit_has_its_own_position_and_noise(tmp_path, monkeypatch):
    jobs = [(name, visit) for name in moved.BODIES for visit in moved.VISITS]
    assert len({moved.position(*job) for job in jobs}) == len(jobs)
    np.savez(tmp_path / "ct.npz", water_clean=np.ones((88, 88, 4)))
    monkeypatch.setattr(sweep, "CT_RECORDINGS", tmp_path / "ct.npz")
    monkeypatch.setattr(moved, "moved_map", lambda *a: np.ones(1))
    monkeypatch.setattr(moved, "measure", lambda body, scanner, sources: np.ones((len(sources), 88, 4)))
    data = [moved.recording(*job) for job in jobs[:3] + jobs[6:8]]
    for i, one in enumerate(data):
        assert np.flatnonzero(one.any(axis=(1, 2))).tolist() == list(range(0, 88, 8))
        noise = one[::8] - 1
        assert noise.std() == pytest.approx(moved.NOISE, rel=0.05)
        for other in data[:i]:
            assert abs(np.corrcoef(noise.ravel(), other[::8].ravel())[0, 1]) < 0.06


def test_spread_by_hand():
    assert moved.spread([1, 2, 3]) == pytest.approx(1)
    assert moved.REAL_CHANGE == pytest.approx(1.96 * np.sqrt(2), abs=0.01)


def test_restart_skips_finished_visits_and_never_mixes_settings(tmp_path, monkeypatch):
    monkeypatch.setattr(moved, "RESULT", str(tmp_path / "{}_{}.npz"))
    monkeypatch.setattr(moved, "BODIES", ("leg05",))
    monkeypatch.setattr(moved, "VISITS", (1, 2))
    monkeypatch.setattr(moved, "recording", lambda name, visit: visit)
    monkeypatch.setattr(moved, "report_visit", lambda *a: None)
    ran = []

    def run_fwi(transmits, visit):
        ran.append(visit)
        if len(ran) == 2:
            raise KeyboardInterrupt  # stopped during the second visit
        return dict(history=[1.0])

    monkeypatch.setattr(moved, "run_fwi", run_fwi)
    with pytest.raises(KeyboardInterrupt):
        moved.main()
    moved.main()
    moved.main()
    assert ran == [1, 2, 2]
    monkeypatch.setattr(moved, "MAX_SHIFT", 1e-3)
    with pytest.raises(ValueError, match="other settings"):
        moved.main()
