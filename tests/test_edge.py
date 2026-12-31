import numpy as np
import pytest

from usct.bodies import FAT_SPEED, MUSCLE_SPEED, add_ellipse
from usct.ct_thigh import CLEAR
from usct.edge import best_loop, find_edge
from usct.measure import finer
from usct.practice import leg_body
from usct.scanner import THIGH
from usct.skin import blur, find_skin

FINE = finer(THIGH)


def wrong(body, truth):
    """Return the misplaced cells, in percent of the true body."""
    return 100 * (body != truth).sum() / truth.sum()


def leg(fat, mm=14):
    """Return a practice leg with this fat speed, blurred about as much as FWI blurs."""
    plain = leg_body(mm)
    return blur(np.where(plain == FAT_SPEED, fat, plain), 1e-3, FINE.dx), plain != 1500


@pytest.mark.parametrize("mm", [6, 14, 24])
@pytest.mark.parametrize("fat", [1435, 1450, 1475])
def test_finds_the_skin_whatever_the_speed_of_fat(fat, mm):
    speed, body = leg(fat, mm)
    assert wrong(find_edge(speed, FINE, CLEAR), body) < 1


def test_the_old_finder_does_not():
    speed, body = leg(1475)
    assert wrong(find_skin(speed, FINE, CLEAR, 25, 1e-3, 15), body) > 5


def test_specks_in_the_water_do_not_pass_for_skin():
    speed, body = leg(1465)
    for angle in np.radians([1, 95, 200, 310]):
        speed = add_ellipse(speed, 0.095 * np.cos(angle), 0.095 * np.sin(angle), 1e-3, 1e-3, 1400.0, FINE.dx)
    assert wrong(find_edge(speed, FINE, CLEAR), body) < 1


def test_noise_moves_the_skin_only_a_little():
    speed, body = leg(1465)
    noise = blur(1500 + np.random.default_rng(0).normal(size=speed.shape), 1.5e-3, FINE.dx) - 1500
    assert wrong(find_edge(speed + 5 * noise / noise.std(), FINE, CLEAR), body) < 2


def test_best_loop_is_smooth_and_closed():
    score = np.zeros((360, 60))
    score[:, 30] = 1
    score[100, 55] = 20  # a tempting speck, 25 steps away
    loop = best_loop(score, stiff=2)
    assert (loop == 30).all()
    wavy = np.rint(30 + 10 * np.sin(np.radians(np.arange(360)))).astype(int)
    score = np.zeros((360, 60))
    score[np.arange(360), wavy] = 10
    assert np.abs(best_loop(score, stiff=0.1) - wavy).max() <= 1
