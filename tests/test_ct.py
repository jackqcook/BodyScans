import numpy as np
import pytest

from usct.bodies import FAT_SPEED, MUSCLE_SPEED
from usct.ct import FOLDER, ct_thigh_map, fill_holes, load_slice, one_thigh
from usct.measure import finer
from usct.scanner import THIGH
from usct.simulate import ricker_pulse, simulate


def fake_slice():
    """A 15 cm round thigh with 2 cm of fat, a hollow femur, and a stray marker on the skin."""
    y, x = np.mgrid[0:512, 0:512]
    r = np.hypot(x - 130, y - 200)  # 1 mm pixels
    hu = np.full((512, 512), -1000.0)
    hu[r <= 75] = -110
    hu[r <= 55] = 40
    hu[r <= 14] = 1000
    hu[r <= 6] = -60  # marrow
    hu[122:126, 129:132] = 1500
    return hu


def test_fill_holes():
    ring = np.zeros((9, 9), bool)
    ring[2:7, 2:7] = True
    ring[4, 4] = False
    assert fill_holes(ring).sum() == 25


def test_thigh_and_bone_are_found_without_the_marker():
    thigh, bone = one_thigh(fake_slice())
    assert abs(thigh.sum() / (np.pi * 75**2) - 1) < 0.01
    assert abs(bone.sum() / (np.pi * 14**2) - 1) < 0.05  # marrow included
    assert not thigh[:124].any()


@pytest.mark.parametrize("scanner", [THIGH, finer(THIGH)])
def test_fake_slice_becomes_the_right_speed_map(scanner):
    speed = ct_thigh_map(fake_slice(), 1e-3, scanner)
    assert set(np.unique(speed)) == {FAT_SPEED, 1500.0, MUSCLE_SPEED}
    inside = speed != 1500
    assert abs(inside.sum() * scanner.dx**2 / (np.pi * 0.075**2) - 1) < 0.02
    assert abs((speed[inside] == FAT_SPEED).mean() - (1 - (55 / 75) ** 2)) < 0.01
    assert speed[scanner.n // 2, scanner.n // 2] == MUSCLE_SPEED  # bone was replaced


def test_a_thigh_too_big_for_the_ring_is_refused():
    with pytest.raises(ValueError):
        ct_thigh_map(fake_slice(), 1.4e-3, THIGH)


@pytest.mark.skipif(not (FOLDER / "cvf2060f.png").exists(),
                    reason="the CT slices are not in git")
def test_real_slice():
    hu, pixel = load_slice("cvf2060")
    assert pixel == pytest.approx(0.9375e-3)
    speed = ct_thigh_map(hu, pixel, THIGH)
    assert 0.40 < (speed[speed != 1500] == FAT_SPEED).mean() < 0.60


def test_thigh_ring_records_the_whole_pulse():
    rows, cols = THIGH.ring()
    assert len(set(zip(rows, cols))) == 88
    far = simulate(THIGH.water(), rows, cols, 0, ricker_pulse(THIGH.n_steps))[0][44]
    expected = 15e-6 + (cols[0] - cols[44]) * THIGH.dx / 1500
    assert abs(far.argmax() * THIGH.dt - expected) < 2e-6
    assert np.abs(far[-20:]).max() < 0.01 * far.max()
