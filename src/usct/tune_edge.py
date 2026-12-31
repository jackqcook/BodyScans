"""Choose the new skin finder's settings on practice legs only.

Run `python -m usct.tune_edge` (under a minute) after `python -m usct.varied_practice` and
`python -m usct.practice_fwi legs`. It scores every option on 24 saved FWI maps: 18 with fat at
1450 m/s and 11, 8 or 4 transmits, and 6 with varied tissue and 11 transmits.
"""
from concurrent.futures import ProcessPoolExecutor
from itertools import product

import numpy as np

from usct import practice_fwi, varied_practice
from usct.budget import FWI_SKIN, score_areas
from usct.compare import onto_fine_grid
from usct.ct_thigh import CLEAR
from usct.edge import find_edge
from usct.measure import finer
from usct.practice import FAT_MM, leg_body, practice_body
from usct.scanner import THIGH
from usct.skin import find_skin

# reach (m), price, stiff, flat (degrees), pool (degrees): see edge.py
OPTIONS = tuple(product((2.5e-3, 3.5e-3), (0.1,), (1, 2, 4, 8), (6, 10, 15), (45,)))
MAPS = tuple((f"{kind} {mm} mm, {t} fire", path.format(mm, t), body, mm)
             for kind, path, body in (("round", practice_fwi.OUTPUT, practice_body),
                                      ("leg", practice_fwi.LEG_MAPS, leg_body))
             for mm in FAT_MM for t in practice_fwi.TRANSMITS) + tuple(
    (f"varied {mm} mm, fat {fat}", varied_practice.OUTPUT.format(mm, fat), leg_body, mm)
    for mm, fat, _ in varied_practice.JOBS)


def score_map(job):
    """Return every option's three errors on one map, after the old finder's and the true outline's."""
    _, path, body, mm = job
    truth, fine = body(mm), finer(THIGH)
    with np.load(path) as saved:
        speed = onto_fine_grid(saved["fwi"], THIGH.dx, fine)
    skins = [find_skin(speed, fine, CLEAR, *FWI_SKIN), truth != 1500, *(find_edge(speed, fine, CLEAR, *o) for o in OPTIONS)]
    return [score_areas(speed, skin, truth) for skin in skins]


def main():
    with ProcessPoolExecutor(8) as pool:
        scores = np.array(list(pool.map(score_map, MAPS)))
    worst = np.abs(scores).max(axis=2)
    varied = np.array([m[0].startswith("varied") for m in MAPS])
    names = ["old finder", "true outline", *map(str, OPTIONS)]
    ranked = 2 + (worst[~varied, 2:].mean(axis=0) + worst[varied, 2:].mean(axis=0)).argsort()
    print("Largest of the three errors (%): average with uniform tissue, average with varied, worst of all")
    for k in (0, 1, *ranked[:5], ranked[-1]):
        print(f"{names[k]:28} {worst[~varied, k].mean():6.2f} {worst[varied, k].mean():6.2f} {worst[:, k].max():6.1f}")
    print("Fat, muscle and mislabeled (%): old finder, true outline, first choice")
    for (name, *_), s in zip(MAPS, scores):
        print(f"{name:24}", *("({:+6.1f} {:+5.1f} {:5.1f})".format(*s[k]) for k in (0, 1, ranked[0])))


if __name__ == "__main__":
    main()
