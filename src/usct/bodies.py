import numpy as np

from usct.geometry import add_disk

FAT_SPEED = 1450.0
MUSCLE_SPEED = 1580.0
LIVER_SPEED = 1595.0  # middle of the published 1555 to 1635 range
GUT_SPEED = 1540.0    # assumed: the usual soft-tissue average
BONE_SPEED = 3183.0   # published average for bone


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


def add_ellipse(c, x, y, half_width, half_height, speed, dx):
    """Return a copy of c with an ellipse set to `speed`.

    (x, y) is its center in meters from the ring's center cell.
    """
    offsets = (np.arange(c.shape[0]) - c.shape[0] // 2) * dx
    inside = ((offsets[None, :] - x) / half_width) ** 2 + ((offsets[:, None] - y) / half_height) ** 2 <= 1
    out = c.copy()
    out[inside] = speed
    return out


def abdomen_map(water, dx, fat_thickness=0.02, bone=True):
    """Return a copy of the water map with a simplified slice through the belly.

    36 x 26 cm, front of the body toward +y, liver on the -x side. It is drawn
    by hand from ellipses, not from a scan. Later shapes cover earlier ones.
    """
    wide, tall = 0.18 - fat_thickness, 0.13 - fat_thickness
    shapes = [  # x, y, half width, half height, speed
        (0, 0, 0.18, 0.13, FAT_SPEED),                              # fat under the skin
        (0, 0, wide, tall, MUSCLE_SPEED),                           # muscle wall
        (0, 0.01, wide - 0.015, tall - 0.025, FAT_SPEED),           # fat around the organs
        (-0.065, 0.02, 0.065, 0.055, LIVER_SPEED),
        (0.055, 0.03, 0.055, 0.04, GUT_SPEED),
        (0.085, -0.03, 0.025, 0.03, GUT_SPEED),                     # kidney
        (-0.085, -0.045, 0.025, 0.02, GUT_SPEED),                   # kidney
        (-0.045, -0.075, 0.035, 0.022, MUSCLE_SPEED),               # back muscles
        (0.045, -0.075, 0.035, 0.022, MUSCLE_SPEED),
        (0, -0.05, 0.024, 0.02, BONE_SPEED if bone else MUSCLE_SPEED),  # spine
    ]
    body = water
    for x, y, half_width, half_height, speed in shapes:
        body = add_ellipse(body, x, y, half_width, half_height, speed, dx)
    return body
