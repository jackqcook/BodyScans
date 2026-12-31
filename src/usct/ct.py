"""Turn a Visible Human CT slice into a sound-speed map of one thigh.

The slices are in data/visible_human, courtesy of the U.S. National Library of
Medicine. A real shape, but still simple tissue: every cell is fat or muscle.
"""
import re
from pathlib import Path

import numpy as np
from matplotlib.pyplot import imread

from usct.bodies import BONE_SPEED, FAT_SPEED, MUSCLE_SPEED
from usct.compare import offsets

FOLDER = Path("data/visible_human")
# Hounsfield units (HU): air is -1000 and water 0. Here fat is near -120, muscle near +30.
BODY_HU, FAT_HU, BONE_HU = -200, -45, 200
SKIN_DEPTH = 3e-3  # meters


def load_slice(name, folder=FOLDER):
    """Return (Hounsfield units, pixel size in meters) for a slice such as 'cvf2060'."""
    header = f"c_{name[1:]}.txt" if name.startswith("cvf") else f"{name}f.txt"
    text = (folder / header).read_text(errors="ignore")
    pixel_mm = float(re.search(r"Image pixel size - X\.*: ([\d.]+)", text)[1])
    return np.rint(imread(folder / f"{name}f.png") * 65535) - 1024, pixel_mm * 1e-3


def grow(allowed, start):
    """Return the part of `allowed` connected to `start` (both True/False maps)."""
    found = allowed & start
    while True:
        bigger = found.copy()
        bigger[1:] |= found[:-1]
        bigger[:-1] |= found[1:]
        bigger[:, 1:] |= found[:, :-1]
        bigger[:, :-1] |= found[:, 1:]
        bigger &= allowed
        if (bigger == found).all():
            return found
        found = bigger


def fill_holes(shape):
    """Return `shape` with every enclosed gap filled in."""
    edge = np.ones_like(shape)
    edge[1:-1, 1:-1] = False
    return ~grow(~shape, edge)


def peel(shape, layers):
    """Return `shape` with this many layers of cells taken off its outside."""
    for _ in range(layers):
        core = (shape[1:-1, 1:-1] & shape[:-2, 1:-1] & shape[2:, 1:-1]
                & shape[1:-1, :-2] & shape[1:-1, 2:])
        shape = np.pad(core, 1)
    return shape


def one_thigh(hu):
    """Return (thigh, bone) maps for the thigh on the left half of the image.

    bone is the femur with the marrow inside it.
    """
    left = np.zeros(hu.shape, bool)
    left[:, : hu.shape[1] // 2] = True
    hard = np.argwhere((hu > BONE_HU) & left)
    middle = np.median(hard, axis=0).astype(int)
    near = np.zeros(hu.shape, bool)
    near[middle[0] - 25 : middle[0] + 26, middle[1] - 25 : middle[1] + 26] = True
    thigh = fill_holes(grow((hu > BODY_HU) & left, (hu > BONE_HU) & near))
    # Peel 5 layers and grow them back, which removes things stuck to the skin.
    thigh &= ~peel(~peel(thigh, 5), 5)
    return thigh, fill_holes((hu > BONE_HU) & near & thigh)


def ct_thigh_map(hu, pixel, scanner, water_speed=1500.0, keep_bone=False):
    """Return a speed map of the thigh, centered in the scanner's ring.

    Two simplifications: bone and marrow become muscle, and skin, which looks like
    muscle on CT, counts as part of the fat layer. With keep_bone, the femur stays, with
    marrow at the speed of fat.
    """
    thigh, bone = one_thigh(hu)
    rows, cols = np.nonzero(thigh)
    center = (rows.min() + rows.max()) / 2, (cols.min() + cols.max()) / 2
    away = offsets(scanner.n, scanner.dx)

    def redraw(image):
        """Move an image onto the scanner's grid, blending between CT pixels."""
        down, across = np.arange(hu.shape[0]), np.arange(hu.shape[1])
        half = np.array([np.interp(center[1] + away / pixel, across, line) for line in image])
        return np.array([np.interp(center[0] + away / pixel, down, line) for line in half.T]).T

    inside = redraw(thigh.astype(float)) >= 0.5
    if np.hypot(away[:, None], away[None, :])[inside].max() > scanner.radius - 0.01:
        raise ValueError("the thigh comes within 1 cm of the sensors")
    # Fill the outside with fat, so blending at the skin cannot invent anything else.
    is_fat = redraw(np.where(thigh, np.where(bone, 30, hu), -120)) < FAT_HU
    deep = peel(inside, round(SKIN_DEPTH / scanner.dx))
    speed = np.where(is_fat | ~deep, FAT_SPEED, MUSCLE_SPEED)
    if keep_bone:
        shell = redraw((bone & (hu > BONE_HU)).astype(float)) >= 0.5
        speed = np.where(redraw(bone.astype(float)) >= 0.5, np.where(shell, BONE_SPEED, FAT_SPEED), speed)
    return np.where(inside, speed, water_speed)
