"""Stage 4, step 4: tune stage 2 as hard as FWI, on bodies that never count.

Run `python -m usct.practice` (about 10 minutes the first time, then about 1). It
needs the water recordings from `python -m usct.ct_thigh`. It picks stage 2's
smoothing and skin finder for each number of transmits, from three made-up legs in
the 22 cm ring. Round thighs were tried first, but what suited circles did badly on
the CT thigh. The skin finder has the same options here as for FWI in practice_fwi.py.
"""
from concurrent.futures import ProcessPoolExecutor
from functools import cache
from itertools import product
from pathlib import Path

import numpy as np

from usct.__main__ import CELL
from usct.bodies import FAT_SPEED, MUSCLE_SPEED, thigh_map
from usct.budget import evenly_spaced, score_areas
from usct.compare import offsets, onto_fine_grid, stage2_map
from usct.ct_thigh import CLEAR, NOISE
from usct.ct_thigh import OUTPUT as CT_RECORDINGS
from usct.measure import finer, measure
from usct.scanner import THIGH
from usct.skin import find_skin

DIAMETER, FAT_MM = 0.15, (6, 14, 24)
TRANSMITS = (88, 44, 22, 11, 8, 4)
LAMS = 10.0 ** np.arange(-6, -1.4, 0.5)
CONTRASTS = (5, 10, 15, 20, 25)  # how different from water, in m/s, counts as skin
SMOOTHS, WINDOWS = (0, 1e-3, 2e-3, 3e-3), (0, 5, 10, 15)  # see skin.find_skin()
OPTIONS = list(product(CONTRASTS, SMOOTHS, WINDOWS))
MAX_DISTORTION = 1.0  # % of a clean leg-like shape a skin finder may get wrong
DRAW = 0  # the practice noise draw
OUTPUT = "data/stage4_practice_{}mm.npz"  # the round thighs, which practice_fwi.py uses
SCORES = "data/stage4_stage2_tuning.npz"  # every error, to see how close the choices were
LEG_OUTPUT = "data/stage4_practice_leg_{}mm.npz"


def practice_body(mm):
    fine = finer(THIGH)
    return thigh_map(fine.water(), DIAMETER, mm * 1e-3, fine.dx)


# Shapes for the leg-shaped practice bodies, one per fat thickness, made up by hand:
# half height and half width of the skin (m), center (m down, m right), bumps in the
# skin (share of its radius, number), and the direction in degrees where fat is thickest.
LEGS = {
    6: (0.084, 0.070, (0.003, -0.004), (0.015, 3), 40),
    14: (0.068, 0.083, (-0.004, 0.003), (0.020, 4), 160),
    24: (0.080, 0.088, (0.002, 0.004), (0.012, 5), 280),
}


def leg_body(mm):
    """Return a made-up leg: a bumpy off-center oval, fat of uneven thickness, and a seam.

    `mm` is the average fat thickness. It varies by 40% either way around the leg. A
    seam of fat 3 mm wide runs into the muscle, as between real muscles.
    """
    return draw_leg(mm, *LEGS[mm])


def draw_leg(mm, tall, wide, center, bump, thickest, uneven=0.4):
    """Return a leg as in leg_body(), from a shape described as in LEGS."""
    (down, right), (size, bumps) = center, bump
    fine = finer(THIGH)
    away = offsets(fine.n, fine.dx)
    y, x = away[:, None] - down, away[None, :] - right
    r, angle = np.hypot(y, x), np.arctan2(y, x)
    skin = (1 + size * np.cos(bumps * angle)) / np.hypot(np.sin(angle) / tall, np.cos(angle) / wide)
    turn = angle - np.radians(thickest)
    muscle_edge = skin - mm * 1e-3 * (1 + uneven * np.cos(turn))
    seam = (np.abs(r * np.sin(turn)) < 1.5e-3) & (np.cos(turn) > 0) & (r > 0.5 * muscle_edge)
    body = np.where(r <= skin, FAT_SPEED, 1500.0)
    return np.where((r <= muscle_edge) & ~seam, MUSCLE_SPEED, body)


def recording(mm, body=practice_body, output=OUTPUT):
    """Return the noise-free recordings of a practice body, making them if needed."""
    path = Path(output.format(mm))
    if not path.exists():
        print(f"Scanning {path.stem}...", flush=True)
        clean = measure(body(mm).astype(np.float32), THIGH).astype(np.float32)
        np.savez(path, thigh_clean=clean)
    return np.load(path)["thigh_clean"]


@cache
def leg_shape():
    """Return a clean, off-center, bumpy oval of fat, and where it is.

    The practice thighs are round and centered, so on them heavy smoothing looks free.
    """
    fine = finer(THIGH)
    away = offsets(fine.n, fine.dx)
    down, right = away[:, None] - 0.004, away[None, :] + 0.003
    angle = np.arctan2(down, right)
    inside = np.hypot(down / 0.070, right / 0.086) <= 1 + 0.02 * np.cos(9 * angle)
    return np.where(inside, 1450.0, 1500.0), inside


@cache
def safe_options():
    """Return the options that keep the shape of a clean leg. FWI must use one of these.

    Stage 2 may use any option. Its fat is so faint that settings which would distort a
    sharp map can be right for it.
    """
    shape, inside = leg_shape()
    return [o for o in OPTIONS
            if 100 * (find_skin(shape, finer(THIGH), CLEAR, *o) != inside).sum() / inside.sum() <= MAX_DISTORTION]


def worst_scores(speed, truth, options):
    """Return the largest of the three errors in percent, for each skin finder option.

    `speed` is on the fine grid. The last entry is the error if the method were simply
    given the true outline.
    """
    skins = [find_skin(speed, finer(THIGH), CLEAR, *o) for o in options] + [truth != 1500]
    return [np.abs(score_areas(speed, skin, truth)).max() for skin in skins]


def noisy(clean_water, clean_thigh):
    """Return the practice draw's (water, thigh) recordings."""
    size = NOISE * clean_water[0, THIGH.n_sensors // 2].max()
    rng = np.random.default_rng(DRAW)
    return [d + rng.normal(0, size, d.shape) for d in (clean_water, clean_thigh)]


def tune_one(mm, transmits):
    """Return the errors for one body and number of transmits: LAM x skin option."""
    water, thigh = noisy(np.load(CT_RECORDINGS)["water_clean"], recording(mm, leg_body, LEG_OUTPUT))
    truth, fire = leg_body(mm), evenly_spaced(THIGH.n_sensors, transmits)
    return [worst_scores(onto_fine_grid(stage2_map(thigh, water, lam, THIGH, fire), CELL, finer(THIGH)), truth, OPTIONS)
            for lam in LAMS]


def main():
    for mm in FAT_MM:
        recording(mm, leg_body, LEG_OUTPUT)  # each one already uses every core, so make them one at a time
    with ProcessPoolExecutor(9) as pool:
        scores = np.array(list(pool.map(tune_one, *zip(*product(FAT_MM, TRANSMITS)))))
    scores = scores.reshape(len(FAT_MM), len(TRANSMITS), len(LAMS), -1)
    np.savez(SCORES, scores=scores, lams=LAMS, options=OPTIONS)
    average = scores.mean(axis=0)
    print("Worst of the three errors (%), averaged over the practice bodies")
    for t, transmits in enumerate(TRANSMITS):
        k, o = np.unravel_index(average[t, :, :-1].argmin(), average[t, :, :-1].shape)
        given = average[t, :, -1].argmin()
        contrast, smooth, window = OPTIONS[o]
        print(f"{transmits:3} transmits: LAM {LAMS[k]:.1e}, contrast {contrast} m/s, smooth {smooth * 1e3:.0f} mm, "
              f"window {window} degrees gives {average[t, k, o]:5.1f}, by body {np.round(scores[:, t, k, o], 1)}; "
              f"given the outline, LAM {LAMS[given]:.1e} gives {average[t, given, -1]:5.1f}")


if __name__ == "__main__":
    main()
