import numpy as np
import pytest

import usct.sweep as sweep
from usct.bodies import FAT_SPEED, thigh_map
from usct.ct import FOLDER
from usct.measure import finer
from usct.practice import LEGS
from usct.scanner import THIGH


def test_every_body_and_count_is_run_once():
    assert sorted(sweep.ORDER) == sorted(sweep.BODIES) and len(set(sweep.BODIES)) == 12
    assert len(sweep.JOBS) == len(set(sweep.JOBS)) == 12 * 5 + 3


def test_made_up_legs_fit_and_have_the_fat_they_should():
    fine = finer(THIGH)
    away = (np.arange(fine.n) - fine.n // 2) * fine.dx
    r = np.hypot(away[:, None], away[None, :])
    for mm in sweep.LEG_MM:
        truth = sweep.true_map(f"leg{mm:02}")
        assert r[truth != 1500].max() < 0.1 - 2e-3
        assert sweep.fat_thickness(truth) == pytest.approx(mm * 1e-3, abs=1.2e-3)
    practice = {(tall, wide) for tall, wide, *_ in LEGS.values()}
    assert not practice & {(s[1], s[2]) for s in sweep.leg_shapes().values()}


@pytest.mark.skipif(not (FOLDER / "cvf2020f.png").exists(), reason="the CT slices are not in git")
def test_ct_legs_are_whole_thighs():
    for name in sweep.CT_LEGS:
        truth = sweep.true_map(name)
        assert 0.4 < (truth[truth != 1500] == FAT_SPEED).mean() < 0.6
        assert 0.015 < (truth != 1500).sum() * finer(THIGH).dx ** 2 < 0.03  # m^2


def test_pass_mark_by_hand():
    fine = finer(THIGH)
    thin, thick = (thigh_map(fine.water(), 0.15, mm, fine.dx) for mm in (0.005, 0.020))
    assert sweep.fat_thickness(thin) == pytest.approx(0.005, abs=1e-4)
    assert sweep.fat_limit(thin) == pytest.approx(10, abs=0.2)  # 0.5 mm of 5 mm
    assert sweep.fat_limit(thick) == 5  # 0.5 mm of 20 mm is only 2.5%
    assert sweep.passes((9, 0, 1), thin) and not sweep.passes((9, 0, 1), thick)
    assert sweep.passes((-5, 5, 5), thick)
    for bad in ((-11, 0, 1), (0, 5.1, 1), (0, 0, 5.1)):
        assert not sweep.passes(bad, thin)


def test_restart_skips_finished_runs_and_never_mixes_settings(tmp_path, monkeypatch):
    monkeypatch.setattr(sweep, "RESULT", str(tmp_path / "{}_{}.npz"))
    monkeypatch.setattr(sweep, "JOBS", (("leg05", 8), ("leg05", 4)))
    monkeypatch.setattr(sweep, "recordings", lambda *a: (None, None))
    monkeypatch.setattr(sweep, "report", lambda *a: None)
    ran = []

    def rebuild(transmits, water, body):
        ran.append(transmits)
        if len(ran) == 2:
            raise KeyboardInterrupt  # stopped during the second run
        return dict(history=[1.0])

    monkeypatch.setattr(sweep, "rebuild", rebuild)
    with pytest.raises(KeyboardInterrupt):
        sweep.main()
    sweep.main()
    sweep.main()
    assert ran == [8, 4, 4]
    monkeypatch.setattr(sweep.budget, "MIN_DROP", 0.5)
    with pytest.raises(ValueError, match="other settings"):
        sweep.main()


def test_repeats_get_new_noise_and_their_own_files(tmp_path, monkeypatch):
    assert len(set(sweep.REPEATS)) == 12 * 3 * 2
    paths = {sweep.result_path(*job) for job in sweep.JOBS + sweep.REPEATS}
    assert len(paths) == len(sweep.JOBS) + len(sweep.REPEATS)  # nothing is overwritten

    quiet = np.ones((88, 88, 4))
    np.savez(tmp_path / "ct.npz", water_clean=quiet)
    monkeypatch.setattr(sweep, "CT_RECORDINGS", tmp_path / "ct.npz")
    monkeypatch.setattr(sweep, "RECORDING", str(tmp_path / "{}.npz"))
    monkeypatch.setattr(sweep, "measure", lambda body, scanner: quiet)
    noise = [sweep.recordings(name, draw)[1] - 1 for name in ("leg05", "leg07") for draw in (0, 1, 2)]
    for i, one in enumerate(noise):
        assert one.std() == pytest.approx(sweep.NOISE, rel=0.05)
        for other in noise[:i]:
            assert abs(np.corrcoef(one.ravel(), other.ravel())[0, 1]) < 0.03
    # The main sweep's noise has not changed.
    old = np.random.default_rng([sweep.SHAPE_SEED, 0]).normal(0, sweep.NOISE, (2, *quiet.shape))[1]
    np.testing.assert_allclose(noise[0], old, atol=1e-12)
