"""Test the new skin finder, edge.find_edge(), on legs that nothing was tuned on.

Run `python -m usct.new_legs` (about 45 minutes) for eight new legs whose fat and muscle speeds
vary, and `python -m usct.new_legs report` for the table. Each is saved as it finishes.
`python -m usct.new_legs old` scores both finders on maps saved earlier in stage 4, without
running FWI. Those legs have been looked at before, so they only show whether anything got worse.

The finder, legs and pass mark were frozen before the first run. See step4.md.
"""
import sys
from concurrent.futures import ProcessPoolExecutor
from functools import cache
from pathlib import Path

import numpy as np

from usct import moved, sweep, tissue
from usct.budget import FWI_SKIN, score_areas
from usct.compare import onto_fine_grid
from usct.ct import ct_thigh_map, load_slice
from usct.ct_thigh import CLEAR
from usct.edge import find_edge
from usct.measure import finer
from usct.pilot import save
from usct.practice import draw_leg
from usct.scanner import THIGH
from usct.skin import find_skin
from usct.varied_practice import TRANSMITS, scan_and_rebuild, vary

SEED = 4051
LEG_MM = (5, 7, 9, 12, 16, 22)  # average fat thickness of the six made-up legs
CT_LEGS = {"cvf2040": False, "cvf2100": True}  # slices not used before, and whether to mirror them
LEGS = (*(f"new{mm:02}" for mm in LEG_MM), *CT_LEGS)
FAT_RANGE, MUSCLE_RANGE = tissue.FAT_RANGE, tissue.MUSCLE_RANGE
RESULT = "data/new_legs_{}.npz"


@cache
def plain_map(name):
    if name in CT_LEGS:
        hu, pixel = load_slice(name)
        return ct_thigh_map(hu[:, ::-1] if CT_LEGS[name] else hu, pixel, finer(THIGH))
    mm = int(name[3:])
    rng = np.random.default_rng([SEED, mm])
    tall, wide = rng.uniform(0.060, 0.086, 2)
    bump = (rng.uniform(0.005, 0.025), int(rng.integers(3, 7)))
    return draw_leg(mm, tall, wide, tuple(rng.uniform(-0.004, 0.004, 2)), bump, rng.uniform(0, 360),
                    rng.uniform(0.2, 0.5))


def speeds():
    """Return {leg: (fat, muscle)}. Each covers its range evenly, in a random order."""
    rng = np.random.default_rng(SEED)
    fat, muscle = (rng.permutation(np.linspace(*r, len(LEGS))) for r in (FAT_RANGE, MUSCLE_RANGE))
    return dict(zip(LEGS, zip(fat, muscle)))


def main():
    for name in LEGS:
        path = Path(RESULT.format(name))
        if not path.exists():
            print(f"{name}: scanning and running FWI...", flush=True)
            rng = np.random.default_rng([SEED, LEGS.index(name)])
            save(path, scan_and_rebuild(vary(plain_map(name), *speeds()[name], rng), rng))
            print(line(("new", name, path, name)), flush=True)
    report()


def both_scores(path, truth):
    """Return {finder: score} for a saved map, and for the true outline."""
    fine = finer(THIGH)
    with np.load(path) as saved:
        speed = onto_fine_grid(saved["fwi"], THIGH.dx, fine)
    skins = {"old": find_skin(speed, fine, CLEAR, *FWI_SKIN), "new": find_edge(speed, fine, CLEAR),
             "given": truth != 1500}
    return {finder: score_areas(speed, skin, truth) for finder, skin in skins.items()}


def truth_of(name, visit=None):
    if name in LEGS:
        return plain_map(name)
    return tissue.plain_map(name) if visit is None else moved.moved_map(name, visit)


def line(job):
    group, label, path, *body = job
    truth = truth_of(*body)
    cells = []
    for finder, score in both_scores(path, truth).items():
        fat, muscle, wrong = score
        verdict = "pass" if sweep.passes(score, truth) else "FAIL"
        cells.append(f"{finder}: fat {fat:+6.1f}% muscle {muscle:+5.1f}% mislabeled {wrong:5.1f}% {verdict}")
    return f"RESULT {group:18} {label:16} " + " | ".join(cells)


def table(jobs):
    """Score saved maps at the same time on several cores, and count the passes in each group."""
    with ProcessPoolExecutor(6) as pool:
        lines = list(pool.map(line, jobs))
    print("\n".join(lines))
    for group in dict.fromkeys(job[0] for job in jobs):
        mine = [text for job, text in zip(jobs, lines) if job[0] == group]
        passed = [sum(text.split(" | ")[f].endswith("pass") for text in mine) for f in range(3)]
        print(f"PASSED {group:18} old {passed[0]}, new {passed[1]}, given the outline {passed[2]}, of {len(mine)}")


def report():
    table([("new", name, RESULT.format(name), name) for name in LEGS if Path(RESULT.format(name)).exists()])


def old_maps():
    jobs = [(f"uniform, {t} fire", f"{name} draw {draw}", sweep.result_path(name, t, draw), name)
            for t in (88, 44, 22, 11, 8, 4) for draw in (0, *sweep.REPEAT_DRAWS) for name in sweep.BODIES]
    jobs += [("moved", f"{name} visit {v}", f"data/moved_{name}_visit{v}.npz", name, v)
             for name in moved.BODIES for v in range(1, 7)]
    for um in (100, 500, 1000):
        jobs += [(f"sensors {um} um off", name, f"data/misplaced_{name}_{um}um.npz", name) for name in moved.BODIES]
    jobs += [(case, name, tissue.RESULT.format(case, name), name) for case, name in tissue.JOBS]
    table([job for job in jobs if Path(job[2]).exists()])


if __name__ == "__main__":
    {"": main, "report": report, "old": old_maps}[" ".join(sys.argv[1:])]()
