import numpy as np
import pytest

import usct.tissue as tissue
from usct import moved, sweep
from usct.bodies import BONE_SPEED, FAT_SPEED, MUSCLE_SPEED
from usct.ct import FOLDER
from usct.measure import finer, measure
from usct.scanner import THIGH, Scanner
from usct.simulate import ricker_pulse, simulate

CELL = finer(THIGH).dx ** 2
needs_ct = pytest.mark.skipif(not (FOLDER / "cvf2020f.png").exists(), reason="the CT slices are not in git")


def test_made_up_femur_replaces_only_muscle():
    for name in ("leg05", "leg09", "leg15"):
        plain, bone = tissue.plain_map(name), tissue.with_bone(name)
        changed = plain != bone
        assert set(plain[changed]) == {MUSCLE_SPEED}
        assert changed.sum() * CELL == pytest.approx(np.pi * tissue.FEMUR**2, rel=0.02)
        assert (bone == BONE_SPEED).sum() * CELL == pytest.approx(
            np.pi * (tissue.FEMUR**2 - tissue.MARROW**2), rel=0.02)


@needs_ct
@pytest.mark.parametrize("name", ["cvf2060", "cvf2020", "cvf2120"])
def test_real_femur_is_a_shell_around_marrow(name):
    plain, bone = tissue.plain_map(name), tissue.with_bone(name)
    changed, shell = plain != bone, bone == BONE_SPEED
    assert 3e-4 < shell.sum() * CELL < 9e-4  # 3 to 9 square centimeters
    assert set(bone[changed]) == {BONE_SPEED, FAT_SPEED}
    rows, cols = np.nonzero(shell)
    assert np.ptp(rows) * finer(THIGH).dx < 0.04 and np.ptp(cols) * finer(THIGH).dx < 0.04


def test_varied_speeds_keep_every_tissue_on_its_side_of_the_cutoff():
    for name in ("leg05", "leg15"):
        plain, varied = tissue.plain_map(name), tissue.with_varied_speeds(name)
        assert (varied[plain == 1500] == 1500).all()
        for speed, (low, high), pattern in ((FAT_SPEED, tissue.FAT_RANGE, tissue.FAT_PATTERN),
                                            (MUSCLE_SPEED, tissue.MUSCLE_RANGE, tissue.MUSCLE_PATTERN)):
            there = varied[plain == speed]
            assert low - 3 < there.mean() < high + 3
            assert there.std() == pytest.approx(pattern, rel=0.15)
            assert ((there < 1515) == (speed == FAT_SPEED)).mean() > 0.995


def test_short_time_steps_give_the_usual_recording_without_bone():
    tiny = Scanner(n=100, dx=0.6e-3, dt=0.2e-6, n_steps=300, n_sensors=4, radius=0.024)
    body = finer(tiny).water()
    body[90:110, 90:110] = FAT_SPEED
    ours, usual = tissue.scan_with_bone(body, [0], tiny), measure(body, tiny, sources=[0])
    assert np.abs(ours - usual)[0, 1:].max() < 0.01 * np.abs(usual[0, 1:]).max()


def test_bone_can_be_scanned():
    tiny = Scanner(n=60, dx=0.6e-3, dt=0.2e-6, n_steps=200, n_sensors=4, radius=0.015)
    body = finer(tiny).water()
    body[50:70, 50:70] = BONE_SPEED
    data = tissue.scan_with_bone(body, [0], tiny)
    assert np.isfinite(data).all() and np.abs(data).max() < 10


def test_jobs_are_the_frozen_ones():
    assert len(tissue.JOBS) == len(set(tissue.JOBS)) == 9 and tissue.PILOT not in tissue.JOBS
    assert {name for _, name in tissue.JOBS} == {*moved.BODIES, "cvf2020"} <= set(sweep.BODIES)


def test_short_steps_match_the_recordings():
    # FWI's simulator with short steps should give the usual recording, with samples in between.
    tiny = Scanner(n=100, dx=0.6e-3, dt=0.2e-6, n_steps=300, n_sensors=4, radius=0.024)
    usual = simulate(tiny.water(), *tiny.ring(), 0, ricker_pulse(300))[0]
    short = simulate(tiny.water(), *tiny.ring(), 0, ricker_pulse(600, 0.1e-6), dt=0.1e-6, strength=0.02)[0]
    ours = tissue.with_short_steps(usual)
    assert ours.shape == (4, 600)
    assert np.abs(ours - short)[1:].max() < 0.02 * np.abs(short[1:]).max()
