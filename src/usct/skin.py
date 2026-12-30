"""Does FWI still work when the skin outline is wrong, or not given at all?

Run `python -m usct.measure` first, then `python -m usct.skin` (about 25 minutes).
FWI's settings are the frozen ones in compare.py. Set before the first run: FWI
holds up if it passes step3.md's rule against stage 2 given the same outline.
"""
import numpy as np

from usct.__main__ import CELL, CUTOFF, DIAMETER, LAM
from usct.bodies import FAT_SPEED, MUSCLE_SPEED, thigh_map
from usct.compare import FINE, fwi_map, offsets, onto_fine_grid, stage2_map
from usct.fat_layers import fwi_passes
from usct.measure import OUTPUT as RECORDINGS
from usct.recover_disk import CLEAR
from usct.scanner import SMALL

SKIN = DIAMETER / 2
# Name, and the radius inside which FWI may change cells. With no outline, all we
# know is that there is water within 1 cm of the sensors.
CASES = (("no outline", CLEAR), ("2 mm too small", SKIN - 2e-3), ("2 mm too big", SKIN + 2e-3))
LAMS = (LAM, 10 * LAM)
DRAW = 1
OUTPUT = "data/stage3_skin_{}.npz"

AWAY = offsets(FINE.n, FINE.dx)
FROM_CENTER = np.hypot(AWAY[:, None], AWAY[None, :])


def blur(speed, width, cell):
    """Average nearby cells with a bell curve. `width` is its standard deviation in meters."""
    if width == 0:
        return speed
    reach = int(np.ceil(3 * width / cell))
    weights = np.exp(-0.5 * (np.arange(-reach, reach + 1) * cell / width) ** 2)
    weights /= weights.sum()
    for axis in (0, 1):
        # Water surrounds everything, so 1500 m/s is right beyond the edges too.
        speed = 1500 + np.apply_along_axis(np.convolve, axis, speed - 1500, weights, mode="same")
    return speed


def find_skin(speed, fine=FINE, clear=CLEAR, contrast=(1500 - FAT_SPEED) / 2, smooth=0, window=0):
    """Return a True/False map of the body, found from a speed map on the fine grid.

    Everything farther than `clear` from the center is known to be water.

    Looks inward from the sensors along 720 directions. The skin is the first place
    the speed differs from water by `contrast` m/s, normally halfway from water to fat. Assumes one
    body that covers the center, with no deep folds.

    Two options stop specks in the water from passing for skin. `smooth` blurs the map
    first, by that many meters. `window` then replaces each direction's skin distance
    with the median within that many degrees on either side, since real skin does not
    jump in and out. Both are off by default, which is what stage 3 used.
    """
    different = np.abs(blur(speed, smooth, fine.dx) - 1500) > contrast
    angles = np.linspace(-np.pi, np.pi, 721)
    radii = np.arange(0, clear, fine.dx / 2)
    center = fine.n // 2
    rows = center + np.rint(radii * np.sin(angles)[:, None] / fine.dx).astype(int)
    cols = center + np.rint(radii * np.cos(angles)[:, None] / fine.dx).astype(int)
    skin = (different[rows, cols] * radii).max(axis=1)  # the outermost hit
    if window:
        reach = round(window * 2)  # directions are half a degree apart
        around = np.arange(720)[:, None] + np.arange(-reach, reach + 1)
        skin = np.median(skin[:720][around % 720], axis=1)
        skin = np.append(skin, skin[0])
    away = offsets(fine.n, fine.dx)
    here = np.arctan2(away[:, None], away[None, :])
    return np.hypot(away[:, None], away[None, :]) <= np.interp(here, angles, skin)


def score_labels(speed, body, truth):
    """Return (% wrong, fat %, average speed error). Both maps are on the fine grid.

    Every cell is labeled water, fat or muscle. Wrong cells are a percentage of the
    true thigh's size, so calling water "fat" counts too. With the true outline this
    matches compare.score().
    """
    is_fat, is_muscle = body & (speed < CUTOFF), body & (speed >= CUTOFF)
    wrong = (is_fat != (truth == FAT_SPEED)) | (is_muscle != (truth == MUSCLE_SPEED))
    inside = truth != 1500
    fat = 100 * is_fat.sum() / max(1, body.sum())
    return 100 * wrong.sum() / inside.sum(), fat, np.abs(speed - truth)[inside].mean()


def main():
    truth = thigh_map(FINE.water(), DIAMETER, dx=FINE.dx)
    true_fat = 100 * np.mean(truth[truth != 1500] == FAT_SPEED)
    saved = np.load(RECORDINGS)
    rng = np.random.default_rng(DRAW)
    water_data, thigh_data = (saved[name] + rng.normal(0, saved["noise_size"], saved[name].shape)
                              for name in ("water_clean", "thigh_clean"))
    stage2s = [onto_fine_grid(stage2_map(thigh_data, water_data, lam), CELL) for lam in LAMS]
    print(f"True fat: {true_fat:.1f}%")
    for case, radius in CASES:
        print(f"{case}, running FWI...", flush=True)
        fwi, history = fwi_map(thigh_data, radius=radius)
        np.savez(OUTPUT.format(case.replace(" ", "_")), fwi=fwi, history=history)
        maps = [*stage2s, onto_fine_grid(fwi, SMALL.dx)]
        given = FROM_CENTER <= radius
        scores = [score_labels(m, find_skin(m) if radius == CLEAR else given, truth) for m in maps]
        for name, (wrong, fat, error) in zip([f"Stage 2, LAM {lam:.0e}" for lam in LAMS] + ["FWI"], scores):
            print(f"RESULT {case:15} {name:20} mislabeled {wrong:5.1f}%  fat {fat:5.1f}% "
                  f"({fat - true_fat:+.1f} points)  speed error {error:.1f} m/s")
        print(f"RESULT {case:15} FWI {'passes' if fwi_passes(scores[-1], scores[:-1], true_fat) else 'FAILS'}"
              f", final J {history[-1]:.2f}", flush=True)


if __name__ == "__main__":
    main()
