import numpy as np
import pytest

from usct import new_legs, sweep, tissue
from usct.bodies import FAT_SPEED, MUSCLE_SPEED
from usct.ct import FOLDER
from usct.ct_thigh import CLEAR
from usct.measure import finer
from usct.practice import FAT_MM, LEGS, leg_body
from usct.scanner import THIGH
from usct.varied_practice import vary


def test_new_legs_really_are_new():
    assert len(new_legs.LEGS) == 8 and not set(new_legs.LEGS) & {*sweep.BODIES, "cvf2060"}
    seen = [sweep.true_map(f"leg{mm:02}") for mm in sweep.LEG_MM] + [leg_body(mm) for mm in FAT_MM]
    for mm in new_legs.LEG_MM:
        assert not any((new_legs.plain_map(f"new{mm:02}") == other).all() for other in seen)


@pytest.mark.parametrize("name", new_legs.LEGS)
def test_new_legs_fit_inside_the_ring(name):
    if name in new_legs.CT_LEGS and not (FOLDER / f"{name}f.png").exists():
        pytest.skip("the CT slices are not in git")
    fine = finer(THIGH)
    away = (np.arange(fine.n) - fine.n // 2) * fine.dx
    body = new_legs.plain_map(name) != 1500
    assert np.hypot(away[:, None], away[None, :])[body].max() < CLEAR


def test_speeds_cover_their_ranges():
    fat, muscle = zip(*new_legs.speeds().values())
    assert (min(fat), max(fat)) == tissue.FAT_RANGE and (min(muscle), max(muscle)) == tissue.MUSCLE_RANGE


def test_vary_changes_only_tissue():
    plain = leg_body(14)
    body = vary(plain, 1465, 1590, np.random.default_rng(0))
    assert (body[plain == 1500] == 1500).all()
    assert body[plain == FAT_SPEED].mean() == pytest.approx(1465, abs=3)
    assert body[plain == MUSCLE_SPEED].mean() == pytest.approx(1590, abs=3)
