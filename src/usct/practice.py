"""Stage 4, step 4: tune stage 2 as hard as FWI, on bodies that never count.

Run `python -m usct.practice` (about 10 minutes the first time, then seconds). It
needs the water recordings from `python -m usct.ct_thigh`. It picks stage 2's
smoothing and skin contrast for each number of transmits, from three round thighs in the 22 cm ring.
"""
from pathlib import Path

import numpy as np

from usct.__main__ import CELL
from usct.bodies import thigh_map
from usct.budget import evenly_spaced, score_areas
from usct.compare import onto_fine_grid, stage2_map
from usct.ct_thigh import CLEAR, NOISE
from usct.ct_thigh import OUTPUT as CT_RECORDINGS
from usct.measure import finer, measure
from usct.scanner import THIGH
from usct.skin import find_skin

DIAMETER, FAT_MM = 0.15, (6, 14, 24)
TRANSMITS = (88, 44, 22, 11, 8, 4)
LAMS = 10.0 ** np.arange(-5, -1.4, 0.5)
CONTRASTS = (5, 10, 15, 20, 25)  # how different from water, in m/s, counts as skin
DRAW = 0  # the practice noise draw
OUTPUT = "data/stage4_practice_{}mm.npz"


def practice_body(mm):
    fine = finer(THIGH)
    return thigh_map(fine.water(), DIAMETER, mm * 1e-3, fine.dx)


def recording(mm):
    """Return the noise-free recordings of a practice body, making them if needed."""
    path = Path(OUTPUT.format(mm))
    if not path.exists():
        print(f"Scanning the practice thigh with {mm} mm of fat...", flush=True)
        np.savez(path, thigh_clean=measure(practice_body(mm).astype(np.float32), THIGH).astype(np.float32))
    return np.load(path)["thigh_clean"]


def worst_scores(speed, truth):
    """Return the largest of the three errors in percent, for each skin contrast.

    The last entry is the error if stage 2 were simply given the true outline.
    """
    fine = finer(THIGH)
    speed = onto_fine_grid(speed, CELL, fine)
    skins = [find_skin(speed, fine, CLEAR, contrast) for contrast in CONTRASTS] + [truth != 1500]
    return [np.abs(score_areas(speed, skin, truth)).max() for skin in skins]


def main():
    water_clean = np.load(CT_RECORDINGS)["water_clean"]
    size = NOISE * water_clean[0, THIGH.n_sensors // 2].max()
    scores = np.zeros((len(FAT_MM), len(TRANSMITS), len(LAMS), len(CONTRASTS) + 1))
    for b, mm in enumerate(FAT_MM):
        clean, truth = recording(mm), practice_body(mm)
        rng = np.random.default_rng(DRAW)
        water, thigh = (d + rng.normal(0, size, d.shape) for d in (water_clean, clean))
        for t, transmits in enumerate(TRANSMITS):
            fire = evenly_spaced(THIGH.n_sensors, transmits)
            for k, lam in enumerate(LAMS):
                scores[b, t, k] = worst_scores(stage2_map(thigh, water, lam, THIGH, fire), truth)

    average = scores.mean(axis=0)
    print("Worst of the three errors (%), averaged over the practice bodies")
    for t, transmits in enumerate(TRANSMITS):
        k, c = np.unravel_index(average[t, :, :-1].argmin(), average[t, :, :-1].shape)
        given = average[t, :, -1].argmin()
        print(f"{transmits:3} transmits: LAM {LAMS[k]:.0e}, contrast {CONTRASTS[c]:2} m/s gives {average[t, k, c]:5.1f}, "
              f"by body {np.round(scores[:, t, k, c], 1)}; given the outline, LAM {LAMS[given]:.0e} "
              f"gives {average[t, given, -1]:5.1f}, by body {np.round(scores[:, t, given, -1], 1)}")


if __name__ == "__main__":
    main()
