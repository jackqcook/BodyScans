"""Stage 4, step 6: tune FWI's skin finder on maps of the practice thighs.

Run `python -m usct.practice_fwi` (about 20 minutes the first time, then seconds). The
pilot showed that with few transmits, specks in the water fool the skin finder. These
maps have the same specks, but come from bodies that never count. Each map is saved as
it finishes.

`python -m usct.practice_fwi legs` (about 30 minutes the first time, then seconds)
checks the frozen choice on the made-up legs. It chooses nothing.
"""
import sys
from pathlib import Path

import numpy as np

from usct.budget import FWI_SKIN, score_areas
from usct.compare import onto_fine_grid
from usct.ct_thigh import CLEAR
from usct.ct_thigh import OUTPUT as CT_RECORDINGS
from usct.measure import finer
from usct.pilot import run_fwi, save
from usct.practice import (FAT_MM, LEG_OUTPUT, leg_body, noisy, practice_body, recording,
                           safe_options, worst_scores)
from usct.scanner import THIGH
from usct.skin import find_skin

TRANSMITS = (11, 8, 4)  # where the specks were worst in the pilot
OUTPUT = "data/stage4_practice_fwi_{}mm_{}.npz"
LEG_MAPS = "data/stage4_practice_fwi_leg_{}mm_{}.npz"


def make_maps(maps=OUTPUT, **body):
    """Run FWI wherever `maps` is missing. `body` is passed on to practice.recording()."""
    water_clean = np.load(CT_RECORDINGS)["water_clean"]
    for mm in FAT_MM:
        missing = [t for t in TRANSMITS if not Path(maps.format(mm, t)).exists()]
        if missing:
            _, thigh = noisy(water_clean, recording(mm, **body))
        for transmits in missing:
            print(f"{mm} mm of fat, {transmits} transmits, running FWI...", flush=True)
            save(maps.format(mm, transmits), run_fwi(transmits, thigh))


def check_legs():
    make_maps(LEG_MAPS, body=leg_body, output=LEG_OUTPUT)
    fine = finer(THIGH)
    for mm in FAT_MM:
        truth = leg_body(mm)
        for transmits in TRANSMITS:
            fwi = onto_fine_grid(np.load(LEG_MAPS.format(mm, transmits))["fwi"], THIGH.dx, fine)
            for name, skin in (("frozen finder", find_skin(fwi, fine, CLEAR, *FWI_SKIN)),
                               ("stage 3's finder", find_skin(fwi, fine, CLEAR)), ("true outline", truth != 1500)):
                fat, muscle, wrong = score_areas(fwi, skin, truth)
                print(f"RESULT {mm:2} mm leg, {transmits:2} transmits, {name:16} fat area {fat:+6.1f}%  "
                      f"muscle area {muscle:+5.1f}%  mislabeled {wrong:5.1f}%", flush=True)


def main():
    make_maps()
    options = safe_options()
    scores = np.zeros((len(FAT_MM), len(TRANSMITS), len(options) + 1))
    for b, mm in enumerate(FAT_MM):
        for t, transmits in enumerate(TRANSMITS):
            fwi = np.load(OUTPUT.format(mm, transmits))["fwi"]
            scores[b, t] = worst_scores(onto_fine_grid(fwi, THIGH.dx, finer(THIGH)), practice_body(mm), options)
    average = scores.mean(axis=(0, 1))
    print("Worst of the three errors (%), averaged over bodies and transmits")
    old = options.index((25, 0, 0))
    for name, o in [("stage 3's finder", old), *((f"choice {n + 1}", o) for n, o in enumerate(average[:-1].argsort()[:12])),
                    ("true outline", -1)]:
        setting = "" if o == -1 else "contrast {} m/s, smooth {:g} m, window {} degrees".format(*options[o])
        print(f"{name:16} {average[o]:6.2f}  {setting}")
        if name in ("stage 3's finder", "choice 1", "true outline"):
            print(f"    rows: {FAT_MM} mm of fat; columns: {TRANSMITS} transmits\n{np.round(scores[:, :, o], 1)}")


if __name__ == "__main__":
    check_legs() if sys.argv[1:] == ["legs"] else main()
