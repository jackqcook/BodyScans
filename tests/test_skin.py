import numpy as np
import pytest

from usct.bodies import add_ellipse, thigh_map
from usct.compare import FINE, score
from usct.ct import FOLDER, ct_thigh_map, load_slice
from usct.measure import finer
from usct.scanner import THIGH
from usct.skin import FROM_CENTER, blur, find_skin, score_labels

TRUTH = thigh_map(FINE.water(), dx=FINE.dx)


def test_find_skin_on_the_true_thigh():
    wrong = find_skin(TRUTH) != (TRUTH != 1500)
    assert wrong.sum() / (TRUTH != 1500).sum() < 0.01


def test_find_skin_on_an_off_center_oval():
    oval = add_ellipse(FINE.water(), 0.01, -0.005, 0.045, 0.035, 1450.0, FINE.dx)
    wrong = find_skin(oval) != (oval != 1500)
    assert wrong.sum() / (oval != 1500).sum() < 0.015


def test_specks_in_the_water_do_not_pass_for_skin():
    oval = add_ellipse(FINE.water(), 0.01, -0.005, 0.045, 0.035, 1450.0, FINE.dx)
    speckled = oval.copy()
    for angle in np.radians([10, 95, 200, 310]):  # one is close to where the angles wrap around
        speckled = add_ellipse(speckled, 0.065 * np.cos(angle), 0.065 * np.sin(angle), 1e-3, 1e-3, 1450.0, FINE.dx)
    body = oval != 1500

    def wrong(**options):
        return (find_skin(speckled, **options) != body).sum() / body.sum()

    assert wrong() > 0.02
    assert wrong(window=5) < 0.015
    assert wrong(smooth=2e-3) < 0.015


def test_blur_keeps_water_and_the_total():
    assert np.allclose(blur(FINE.water(), 2e-3, FINE.dx), 1500)
    spot = add_ellipse(FINE.water(), 0.01, 0, 0.005, 0.005, 1450.0, FINE.dx)
    np.testing.assert_allclose((blur(spot, 2e-3, FINE.dx) - 1500).sum(), (spot - 1500).sum())


def test_scoring_matches_compare_when_the_outline_is_right():
    # Fat 1 mm too thick, so there is something to get wrong.
    guess = thigh_map(FINE.water(), fat_thickness=0.011, dx=FINE.dx)
    np.testing.assert_allclose(score_labels(guess, TRUTH != 1500, TRUTH), score(guess, FINE.dx, TRUTH))


def test_a_too_big_outline_costs_the_extra_ring():
    # A 62 mm outline on a 60 mm thigh calls a 2 mm ring of water "fat".
    wrong, _, _ = score_labels(TRUTH, FROM_CENTER <= 0.062, TRUTH)
    assert abs(wrong - 100 * ((62 / 60) ** 2 - 1)) < 0.3


@pytest.mark.skipif(not (FOLDER / "cvf2060f.png").exists(), reason="the CT slices are not in git")
def test_find_skin_on_the_ct_thigh():
    fine = finer(THIGH)
    truth = ct_thigh_map(*load_slice("cvf2060"), fine)
    wrong = find_skin(truth, fine, 0.1) != (truth != 1500)
    assert wrong.sum() / (truth != 1500).sum() < 0.01
