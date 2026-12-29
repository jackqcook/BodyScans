import numpy as np

from usct.bodies import FAT_SPEED
from usct.budget import STAGE2_SETTINGS
from usct.compare import offsets
from usct.measure import finer
from usct.practice import CONTRASTS, DIAMETER, FAT_MM, LAMS, TRANSMITS, practice_body
from usct.scanner import THIGH
from usct.skin import find_skin


def test_practice_bodies_have_the_right_amount_of_fat():
    for mm in FAT_MM:
        body = practice_body(mm)
        by_hand = 1 - ((DIAMETER / 2 - mm * 1e-3) / (DIAMETER / 2)) ** 2
        assert abs((body[body != 1500] == FAT_SPEED).mean() - by_hand) < 0.005


def test_frozen_settings_are_ones_that_were_tried():
    assert set(STAGE2_SETTINGS) == set(TRANSMITS)
    for lam, contrast, lam_with_outline in STAGE2_SETTINGS.values():
        assert contrast in CONTRASTS
        assert np.isclose(LAMS, lam).any() and np.isclose(LAMS, lam_with_outline).any()


def test_a_faint_ring_needs_a_lower_skin_contrast():
    fine = finer(THIGH)
    away = offsets(fine.n, fine.dx)
    r = np.hypot(away[:, None], away[None, :])
    faint = np.where(r <= 0.06, 1580.0, np.where(r <= 0.07, 1485.0, 1500.0))  # 15 m/s from water
    assert abs(r[find_skin(faint, fine, 0.1)].max() - 0.06) < 5e-4
    assert abs(r[find_skin(faint, fine, 0.1, contrast=10)].max() - 0.07) < 5e-4
