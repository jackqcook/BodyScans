"""Stage 4: how few transmits still measure fat and muscle? See step4.md."""
import numpy as np

from usct.__main__ import CUTOFF
from usct.bodies import FAT_SPEED, MUSCLE_SPEED


def evenly_spaced(n_sensors, transmits):
    """Return which sensors fire, evenly spaced around the ring, starting with sensor 0."""
    if transmits < 1 or n_sensors % transmits:
        raise ValueError(f"{transmits} transmits cannot be evenly spaced over {n_sensors} sensors")
    return list(range(0, n_sensors, n_sensors // transmits))


def percent_off(found, true):
    """Return the error in percent of the truth, or nan when there is none to find."""
    return 100 * (found / true - 1) if true else float("nan")


def score_areas(speed, body, truth):
    """Return (fat area error %, muscle area error %, % of the body mislabeled).

    speed, body and truth are on the same grid. `body` is where the method thinks the
    body is, so a skin found in the wrong place counts as an error. Mislabeled cells
    are counted as in skin.score_labels(), as a share of the true body.
    """
    is_fat, is_muscle = body & (speed < CUTOFF), body & (speed >= CUTOFF)
    true_fat, true_muscle = truth == FAT_SPEED, truth == MUSCLE_SPEED
    wrong = (is_fat != true_fat) | (is_muscle != true_muscle)
    return (percent_off(is_fat.sum(), true_fat.sum()),
            percent_off(is_muscle.sum(), true_muscle.sum()),
            100 * wrong.sum() / (true_fat | true_muscle).sum())
