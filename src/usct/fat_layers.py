"""Build step 8: does FWI still win at other fat thicknesses? One noise draw each.

Run `python -m usct.measure` and `python -m usct.compare` first, then
`python -m usct.fat_layers` (about 45 minutes). FWI's settings are frozen in
compare.py. It must beat the BETTER of two stage 2 settings on each body.
"""
from pathlib import Path

import numpy as np

from usct.__main__ import CELL, DIAMETER, LAM
from usct.bodies import FAT_SPEED, thigh_map
from usct.compare import FINE, fwi_map, score, stage2_map
from usct.compare import OUTPUT as TEN_MM_MAPS
from usct.measure import OUTPUT as RECORDINGS
from usct.measure import measure
from usct.scanner import SMALL

THICKNESSES = (10, 0, 5, 20)  # mm. 10 is already done, so it comes first
LAMS = (LAM, 10 * LAM)
DRAW = 1
OUTPUT = "data/stage3_fat_{}mm.npz"


def fwi_passes(fwi, stage2s, true_fat):
    """Apply step3.md's rule. Each score is (% mislabeled, fat %, speed error)."""
    return fwi[0] <= min(s[0] for s in stage2s) / 2 and abs(fwi[1] - true_fat) < 1


def main():
    saved = np.load(RECORDINGS)
    noise_size = saved["noise_size"]
    for mm in THICKNESSES:
        truth = thigh_map(FINE.water(), DIAMETER, mm * 1e-3, FINE.dx)
        true_fat = 100 * np.mean(truth[truth != 1500] == FAT_SPEED)
        print(f"{mm} mm of fat, true fat {true_fat:.1f}%", flush=True)
        clean = saved["thigh_clean"] if mm == 10 else measure(truth.astype(np.float32), SMALL)

        rng = np.random.default_rng(DRAW)
        water_data, thigh_data = (d + rng.normal(0, noise_size, d.shape) for d in (saved["water_clean"], clean))
        stage2s = [stage2_map(thigh_data, water_data, lam) for lam in LAMS]
        if mm == 10 and Path(TEN_MM_MAPS.format(DRAW)).exists():
            done = np.load(TEN_MM_MAPS.format(DRAW))  # the same recordings and noise
            fwi, history = done["fwi"], done["history"]
        else:
            fwi, history = fwi_map(thigh_data)

        scores = [score(m, CELL, truth) for m in stage2s] + [score(fwi, SMALL.dx, truth)]
        for name, (wrong, fat, error) in zip([f"Stage 2, LAM {lam:.0e}" for lam in LAMS] + ["FWI"], scores):
            print(f"RESULT {mm:2} mm  {name:20} mislabeled {wrong:4.1f}%  fat {fat:5.1f}% "
                  f"({fat - true_fat:+.1f} points)  speed error {error:.1f} m/s")
        print(f"RESULT {mm:2} mm  FWI {'passes' if fwi_passes(scores[-1], scores[:-1], true_fat) else 'FAILS'} "
              "against the better stage 2", flush=True)
        np.savez(OUTPUT.format(mm), clean=np.float32(clean), stage2=stage2s, fwi=fwi, history=history)


if __name__ == "__main__":
    main()
