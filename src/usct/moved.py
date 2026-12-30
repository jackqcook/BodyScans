"""Stage 4, step 10: scan the same leg again in a new position. How much do the numbers change?

Run `python -m usct.moved` (about 2 hours), or `python -m usct.moved report` for the table of
what has finished. Each scan is saved as it finishes and is not run again, so after a crash or
a closed laptop, run the same command to carry on.

Every visit shifts and turns the leg a little and has its own noise. The main sweep and its
repeats already scanned the same legs three times without moving them, which shows how much of
the change is noise alone. The plan was frozen before the first run. See step4.md.
"""
import sys
from pathlib import Path

import numpy as np

from usct import sweep
from usct.budget import FWI_SKIN, evenly_spaced, score_areas
from usct.compare import offsets, onto_fine_grid
from usct.ct_thigh import CLEAR, NOISE
from usct.measure import finer, measure
from usct.pilot import run_fwi, save
from usct.scanner import THIGH
from usct.skin import find_skin

TRANSMITS = 11
# Thin to thick, and a real shape. cvf2020 is too wide to move safely inside the ring.
BODIES = ("leg05", "leg09", "leg15", "cvf2120")
VISITS = tuple(range(1, 7))
MAX_SHIFT, MAX_TURN = 5e-3, 5.0  # meters, in any direction, and degrees either way
SEED = 10
STILL_DRAWS = (0, *sweep.REPEAT_DRAWS)
# Two visits differ by less than this many standard deviations 95% of the time: 1.96 * sqrt(2).
REAL_CHANGE = 2.77
RESULT = "data/moved_{}_visit{}.npz"


def position(name, visit):
    """Return (meters down, meters right, degrees turned) for one visit, chosen at random."""
    rng = np.random.default_rng([SEED, sweep.BODIES.index(name), visit])
    distance, direction = MAX_SHIFT * np.sqrt(rng.uniform()), rng.uniform(0, 2 * np.pi)
    return distance * np.sin(direction), distance * np.cos(direction), rng.uniform(-MAX_TURN, MAX_TURN)


def move(body, down, right, turn):
    """Return a fine-grid map turned about the ring's center, then shifted.

    Each new cell looks up which old cell landed on it, so no in-between speeds appear.
    """
    fine = finer(THIGH)
    away, angle = offsets(fine.n, fine.dx), np.radians(turn)
    y, x = away[:, None] - down, away[None, :] - right
    rows = np.rint((np.cos(angle) * y - np.sin(angle) * x) / fine.dx).astype(int) + fine.n // 2
    cols = np.rint((np.sin(angle) * y + np.cos(angle) * x) / fine.dx).astype(int) + fine.n // 2
    on_map = (rows >= 0) & (rows < fine.n) & (cols >= 0) & (cols < fine.n)
    return np.where(on_map, body[rows.clip(0, fine.n - 1), cols.clip(0, fine.n - 1)], 1500.0)


def moved_map(name, visit):
    return move(sweep.true_map(name), *position(name, visit))


def recording(name, visit):
    """Scan one visit and add noise. Sensors that never fire are left as zeros."""
    fire = evenly_spaced(THIGH.n_sensors, TRANSMITS)
    clean = measure(moved_map(name, visit).astype(np.float32), THIGH, sources=fire)
    water = np.load(sweep.CT_RECORDINGS)["water_clean"]
    size = NOISE * water[0, THIGH.n_sensors // 2].max()
    rng = np.random.default_rng([SEED, sweep.BODIES.index(name), visit, 1])
    data = np.zeros((THIGH.n_sensors, *clean.shape[1:]))
    data[fire] = clean + rng.normal(0, size, clean.shape)
    return data


def settings(name, visit):
    return repr((sweep.settings(), TRANSMITS, position(name, visit)))


def load(name, visit):
    """Return a saved result, or None if it has not run."""
    path = Path(RESULT.format(name, visit))
    if not path.exists():
        return None
    with np.load(path) as saved:
        if str(saved["settings"]) != settings(name, visit):
            raise ValueError(f"{path} was made with other settings")
        return dict(saved)


def score(fwi, truth):
    """Return FWI's (fat area error %, muscle area error %, mislabeled %), with no outline given."""
    fine = finer(THIGH)
    speed = onto_fine_grid(fwi, THIGH.dx, fine)
    return score_areas(speed, find_skin(speed, fine, CLEAR, *FWI_SKIN), truth)


def spread(errors):
    """Return the standard deviation from one visit to the next."""
    return np.std(errors, ddof=1)


def report_visit(name, visit, saved):
    down, right, turn = position(name, visit)
    truth = moved_map(name, visit)
    fat, muscle, wrong = result = score(saved["fwi"], truth)
    print(f"RESULT {name:8} visit {visit}: {down * 1e3:+4.1f} mm down, {right * 1e3:+4.1f} mm right, {turn:+4.1f} deg  "
          f"fat area {fat:+5.1f}%  muscle area {muscle:+5.1f}%  mislabeled {wrong:4.1f}%  "
          f"{'pass' if sweep.passes(result, truth) else 'FAIL'}  "
          f"({len(saved['history']) - 1} updates, {saved['minutes']:.0f} min)", flush=True)
    return result


def main():
    for visit in VISITS:
        for name in BODIES:  # legs take turns, so a run that stops early still says something
            if load(name, visit) is None:
                print(f"{name}: visit {visit}, scanning and running FWI...", flush=True)
                save(RESULT.format(name, visit),
                     dict(run_fwi(TRANSMITS, recording(name, visit)), settings=settings(name, visit)))
                report_visit(name, visit, load(name, visit))


def report():
    """Print every visit, then how much the answers spread with and without moving."""
    rows = []
    for name in BODIES:
        results = [report_visit(name, v, saved) for v in VISITS if (saved := load(name, v)) is not None]
        if len(results) < 2:
            continue
        truth = sweep.true_map(name)
        still = [score(sweep.load(name, TRANSMITS, draw)["fwi"], truth) for draw in STILL_DRAWS]
        rows.append((name, len(results), 1e3 * sweep.fat_thickness(truth), np.array(results), np.array(still)))
    print("\nSpread from visit to visit (standard deviation, % of the area), and the smallest change that is real")
    for name, n, mm, moved, still in rows:
        fat, muscle = spread(moved[:, 0]), spread(moved[:, 1])
        print(f"  {name:8} {n} visits  fat: moved {fat:4.2f}, still {spread(still[:, 0]):4.2f}, "
              f"real change {REAL_CHANGE * fat:4.1f}% (about {REAL_CHANGE * fat * mm / 100:4.2f} mm)  "
              f"muscle: moved {muscle:4.2f}, still {spread(still[:, 1]):4.2f}, real change {REAL_CHANGE * muscle:4.1f}%")


if __name__ == "__main__":
    {"": main, "report": report}[" ".join(sys.argv[1:])]()
