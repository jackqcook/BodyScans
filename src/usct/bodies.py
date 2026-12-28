import numpy as np

from usct.geometry import add_disk

FAT_SPEED = 1450.0
MUSCLE_SPEED = 1580.0


def thigh_map(water, diameter=0.12, fat_thickness=0.01, dx=0.6e-3):
    """Return a copy of the water map with a round thigh in the center.

    The thigh is a fat disk with a smaller muscle disk on top. Sizes in meters.
    """
    radius = diameter / 2
    body = add_disk(water, radius, FAT_SPEED, dx)
    return add_disk(body, radius - fat_thickness, MUSCLE_SPEED, dx)


def fat_percent(is_fat, is_muscle):
    """Return 100 * fat / (fat + muscle), given two True/False maps of cells."""
    fat, muscle = np.sum(is_fat), np.sum(is_muscle)
    return 100 * fat / (fat + muscle)
