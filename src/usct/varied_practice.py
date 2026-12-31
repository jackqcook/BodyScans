"""Practice legs whose fat and muscle speeds vary, for building a better skin finder.

Run `python -m usct.varied_practice` (about 30 minutes). It scans the three made-up practice
legs from practice.py twice each, once with slow fat and once with fast fat, and runs FWI with
11 transmits. Each map is saved as it finishes and is not run again. None of these legs count.
"""
from pathlib import Path

import numpy as np

from usct.bodies import FAT_SPEED, MUSCLE_SPEED
from usct.budget import evenly_spaced
from usct.ct_thigh import NOISE
from usct.ct_thigh import OUTPUT as CT_RECORDINGS
from usct.measure import finer, measure
from usct.pilot import run_fwi, save
from usct.practice import FAT_MM, leg_body
from usct.scanner import THIGH
from usct.skin import blur

TRANSMITS = 11
SPEEDS = ((1470, 1590), (1440, 1565))  # average fat and muscle speeds, in m/s
FAT_PATTERN, MUSCLE_PATTERN, PATTERN_WIDTH = 10, 15, 2e-3  # as in tissue.py
JOBS = tuple((mm, fat, muscle) for fat, muscle in SPEEDS for mm in FAT_MM)
OUTPUT = "data/varied_practice_{}mm_{}.npz"
SEED = 77


def vary(plain, fat, muscle, rng):
    """Give each tissue its own average speed, plus random patches a few millimeters across."""
    pattern = blur(1500 + rng.normal(size=plain.shape), PATTERN_WIDTH, finer(THIGH).dx) - 1500
    pattern /= pattern.std()
    body = np.where(plain == FAT_SPEED, fat + FAT_PATTERN * pattern, plain)
    return np.where(plain == MUSCLE_SPEED, muscle + MUSCLE_PATTERN * pattern, body)


def scan_and_rebuild(body, rng):
    """Scan a body with 11 transmits and the usual 5% noise, then run FWI from water."""
    fire = evenly_spaced(THIGH.n_sensors, TRANSMITS)
    clean = measure(body.astype(np.float32), THIGH, sources=fire)
    size = NOISE * np.load(CT_RECORDINGS)["water_clean"][0, THIGH.n_sensors // 2].max()
    data = np.zeros((THIGH.n_sensors, *clean.shape[1:]))  # sensors that never fire stay at zero
    data[fire] = clean + rng.normal(0, size, clean.shape)
    return run_fwi(TRANSMITS, data)


def main():
    for mm, fat, muscle in JOBS:
        path = Path(OUTPUT.format(mm, fat))
        if not path.exists():
            print(f"{mm} mm practice leg, fat near {fat} m/s: scanning and running FWI...", flush=True)
            rng = np.random.default_rng([SEED, mm, fat])
            save(path, scan_and_rebuild(vary(leg_body(mm), fat, muscle, rng), rng))


if __name__ == "__main__":
    main()
