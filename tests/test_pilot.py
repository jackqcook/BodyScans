import numpy as np
import pytest

import usct.pilot as pilot
from usct.measure import finer
from usct.scanner import THIGH


@pytest.fixture
def small_run(tmp_path, monkeypatch):
    """The pilot with fake recordings and a fake FWI, to test only the bookkeeping."""
    fine = finer(THIGH)
    away = (np.arange(fine.n) - fine.n // 2) * fine.dx
    r = np.hypot(away[:, None], away[None, :])
    truth = np.where(r < 0.07, 1580.0, np.where(r < 0.08, 1450.0, 1500.0))
    quiet = np.ones((88, 88, 4))
    np.savez(tmp_path / "ct.npz", truth=truth, water_clean=quiet, thigh_clean=quiet)
    monkeypatch.setattr(pilot, "CT_RECORDINGS", tmp_path / "ct.npz")
    monkeypatch.setattr(pilot, "OUTPUT", str(tmp_path / "pilot_{}.npz"))
    ran = []

    def rebuild(transmits, water, thigh):
        ran.append(transmits)
        cells = 2 * round(THIGH.radius / pilot.CELL) + 1
        return dict(stage2=[np.full((cells, cells), 1500.0)] * 3, fwi=truth[::2, ::2], history=[2.0, 1.0],
                    maps=[], noise_J=1.0, minutes=0.0)

    monkeypatch.setattr(pilot, "rebuild", rebuild)
    return ran, tmp_path, truth


def test_restart_runs_only_what_is_missing(small_run, capsys):
    ran, folder, _ = small_run
    pilot.main([8, 4])
    first = capsys.readouterr().out
    pilot.main([8, 4])
    again = capsys.readouterr().out
    assert ran == [8, 4]
    results = [[line for line in out.splitlines() if line.startswith("RESULT")] for out in (first, again)]
    assert results[0] == results[1] and len(results[0]) == 12
    (folder / "pilot_4.npz").unlink()
    pilot.main([8, 4])
    assert ran == [8, 4, 4]


def test_a_crash_while_saving_leaves_no_result(tmp_path, monkeypatch):
    def crash(f, **results):
        f.write(b"half")
        raise OSError("disk full")
    monkeypatch.setattr(np, "savez", crash)
    with pytest.raises(OSError):
        pilot.save(tmp_path / "x.npz", {})
    assert not (tmp_path / "x.npz").exists()


def test_a_perfect_map_scores_near_zero(small_run):
    _, folder, truth = small_run
    pilot.main([4])
    with np.load(folder / "pilot_4.npz") as saved:
        fat, muscle, wrong = pilot.scores(4, saved, truth)["FWI, given outline"]
    assert abs(fat) < 3 and abs(muscle) < 1 and wrong < 2
