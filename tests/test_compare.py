import numpy as np

from usct.bodies import FAT_SPEED, MUSCLE_SPEED, thigh_map
from usct.compare import FINE, score
from usct.scanner import SMALL

TRUTH = thigh_map(FINE.water(), dx=FINE.dx)


def test_score_of_the_true_map_is_nearly_perfect():
    wrong, fat, error = score(thigh_map(SMALL.water()), SMALL.dx, TRUTH)
    assert wrong < 1  # only the 0.6 mm steps along the edge
    assert abs(fat - 100 * (1 - (50 / 60) ** 2)) < 0.5
    assert error < 3


def test_score_counts_every_wrong_label():
    # Swapping fat and muscle gets everything wrong.
    swapped = np.where(TRUTH == FAT_SPEED, MUSCLE_SPEED, FAT_SPEED)
    wrong, fat, _ = score(swapped, FINE.dx, TRUTH)
    assert wrong == 100
    assert abs(fat - 100 * (50 / 60) ** 2) < 0.5
