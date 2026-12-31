"""Stage 4, step 5: the pilot. One CT thigh, scanned with fewer and fewer transmits.

Run `python -m usct.pilot` (60 to 90 minutes), or `python -m usct.pilot 8 4` for only
some transmit counts. It needs the recordings from `python -m usct.ct_thigh`. Each
count is saved as it finishes and is not run again, so stopping loses at most the
counts in progress. Delete data/stage4_pilot_*.npz to start over.
"""
import os
import sys
import time
from pathlib import Path

import numpy as np

from usct.__main__ import CELL
from usct.budget import (FWI_SKIN, MAX_UPDATES, STAGE2_SETTINGS, evenly_spaced, noise_misfit,
                         score_areas, stopping_rule)
from usct.compare import fwi_map, onto_fine_grid, stage2_map
from usct.ct_thigh import CLEAR, add_noise
from usct.ct_thigh import OUTPUT as CT_RECORDINGS
from usct.measure import finer
from usct.scanner import THIGH
from usct.skin import find_skin

TRANSMITS = tuple(STAGE2_SETTINGS)
STAGE3_LAM = 1e-3  # did better on this thigh in stage 3 than the tuned setting may
OUTPUT = "data/stage4_pilot_{}.npz"


def run_fwi(transmits, thigh_data, places=None, scanner=THIGH):
    """Run FWI from water with no outline, using the stopping rule. Return what to save.

    `places` is where FWI thinks the sensors are, as in fwi_map(). `scanner` can be THIGH with
    shorter time steps, if thigh_data has them too.
    """
    fire = evenly_spaced(THIGH.n_sensors, transmits)
    noise_J = noise_misfit(thigh_data, fire)
    maps, start = [], time.time()
    fwi, history = fwi_map(thigh_data, lambda c, J: maps.append(c.astype(np.float32)), CLEAR, scanner, fire,
                           n_updates=MAX_UPDATES, stop=stopping_rule(noise_J), places=places)
    return dict(fwi=fwi, history=history, maps=maps, noise_J=noise_J, minutes=(time.time() - start) / 60)


def rebuild(transmits, water_data, thigh_data):
    """Run both methods. This never sees the true map."""
    fire = evenly_spaced(THIGH.n_sensors, transmits)
    lam, _, lam_given = STAGE2_SETTINGS[transmits]
    stage2 = [stage2_map(thigh_data, water_data, k, THIGH, fire) for k in (lam, STAGE3_LAM, lam_given)]
    return dict(stage2=stage2, **run_fwi(transmits, thigh_data))


def save(path, results):
    """Write to a temporary file first, so a crash cannot leave a half-written result."""
    unfinished = f"{path}.part"
    with open(unfinished, "wb") as f:
        np.savez(f, **results)
    os.replace(unfinished, path)


def scores(transmits, saved, truth):
    """Return {method: (fat area error %, muscle area error %, mislabeled %)}."""
    fine, outline = finer(THIGH), truth != 1500
    tuned, stage3, given = (onto_fine_grid(m, CELL, fine) for m in saved["stage2"])
    fwi = onto_fine_grid(saved["fwi"], THIGH.dx, fine)
    return {
        "FWI": score_areas(fwi, find_skin(fwi, fine, CLEAR, *FWI_SKIN), truth),
        "Stage 2, tuned": score_areas(tuned, find_skin(tuned, fine, CLEAR, *STAGE2_SETTINGS[transmits][1]), truth),
        "Stage 2, stage 3's setting": score_areas(stage3, find_skin(stage3, fine, CLEAR, *FWI_SKIN), truth),
        "FWI, given outline": score_areas(fwi, outline, truth),
        "Stage 2, given outline": score_areas(given, outline, truth),
    }


def report(transmits, saved, truth):
    history = saved["history"]
    print(f"RESULT {transmits:3} transmits: FWI took {len(history) - 1} updates, {saved['minutes']:.0f} min, "
          f"final J {history[-1]:.2f}, noise alone gives {saved['noise_J']:.2f}")
    for name, (fat, muscle, wrong) in scores(transmits, saved, truth).items():
        print(f"RESULT {transmits:3} {name:27} fat area {fat:+6.1f}%  muscle area {muscle:+6.1f}%  "
              f"mislabeled {wrong:5.1f}%", flush=True)


def main(counts):
    recorded = np.load(CT_RECORDINGS)
    truth = recorded["truth"]
    water_data, thigh_data, _ = add_noise(recorded["water_clean"], recorded["thigh_clean"])
    for transmits in counts:
        path = Path(OUTPUT.format(transmits))
        if not path.exists():
            print(f"{transmits} transmits, running FWI...", flush=True)
            save(path, rebuild(transmits, water_data, thigh_data))
        with np.load(path) as saved:
            report(transmits, saved, truth)


if __name__ == "__main__":
    main([int(a) for a in sys.argv[1:]] or TRANSMITS)
