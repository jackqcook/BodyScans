import numpy as np
import pytest

from usct.bodies import FAT_SPEED
from usct.budget import FWI_SKIN, STAGE2_SETTINGS
from usct.compare import offsets
from usct.measure import finer
from usct.practice import DIAMETER, FAT_MM, LAMS, OPTIONS, TRANSMITS, leg_body, practice_body, safe_options
from usct.scanner import THIGH
from usct.skin import find_skin


def test_practice_bodies_have_the_right_amount_of_fat():
    for mm in FAT_MM:
        body = practice_body(mm)
        by_hand = 1 - ((DIAMETER / 2 - mm * 1e-3) / (DIAMETER / 2)) ** 2
        assert abs((body[body != 1500] == FAT_SPEED).mean() - by_hand) < 0.005


def test_legs_have_about_the_right_fat_and_fit_the_ring():
    fine = finer(THIGH)
    away = offsets(fine.n, fine.dx)
    r = np.hypot(away[:, None], away[None, :])
    for mm in FAT_MM:
        body = leg_body(mm)
        inside = body != 1500
        assert r[inside].max() < 0.1 - 5e-3  # clear water next to where FWI may change cells
        # Fat area is close to its average thickness times the way around its middle.
        radius = np.sqrt(inside.sum() * fine.dx**2 / np.pi)
        by_hand = np.pi * (radius**2 - (radius - mm * 1e-3) ** 2)
        seam = 3e-3 * 0.5 * (radius - mm * 1e-3)
        assert (body == FAT_SPEED).sum() * fine.dx**2 == pytest.approx(by_hand + seam, rel=0.08)


def test_frozen_settings_are_ones_that_were_tried():
    assert set(STAGE2_SETTINGS) == set(TRANSMITS)
    for lam, finder, lam_with_outline in STAGE2_SETTINGS.values():
        assert finder in OPTIONS
        assert np.isclose(LAMS, lam).any() and np.isclose(LAMS, lam_with_outline).any()
    assert FWI_SKIN in safe_options()


def test_the_leg_shape_bars_finders_that_distort():
    assert (25, 0, 0) in safe_options()  # stage 3's
    assert (5, 3e-3, 15) not in safe_options()


def test_a_faint_ring_needs_a_lower_skin_contrast():
    fine = finer(THIGH)
    away = offsets(fine.n, fine.dx)
    r = np.hypot(away[:, None], away[None, :])
    faint = np.where(r <= 0.06, 1580.0, np.where(r <= 0.07, 1485.0, 1500.0))  # 15 m/s from water
    assert abs(r[find_skin(faint, fine, 0.1)].max() - 0.06) < 5e-4
    assert abs(r[find_skin(faint, fine, 0.1, contrast=10)].max() - 0.07) < 5e-4
