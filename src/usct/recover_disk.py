"""Stage 3's first inversion: find a hidden disk. Run with: python -m usct.recover_disk

The easy setting: no noise, and the same simulator makes the data and the guess.
"""
from pathlib import Path

import numpy as np

from usct.bodies import FAT_SPEED, add_ellipse
from usct.fwi import invert
from usct.scan import scan
from usct.scanner import SMALL
from usct.simulate import ricker_pulse

X, Y, RADIUS = 0.02, 0.015, 0.02  # the hidden disk, in meters
SOURCES = range(0, 64, 4)
CLEAR = 0.07  # cells farther than this from the center are known to be water
# Set before the first run: how close counts as recovered.
SPEED_LIMIT, RADIUS_LIMIT = 10.0, 2e-3  # m/s, meters
OUTPUT = Path("data/stage3_disk.npz")


def distance_from(x, y, scanner=SMALL):
    """Return each cell's distance in meters from the point (x, y)."""
    offsets = (np.arange(scanner.n) - scanner.n // 2) * scanner.dx
    return np.hypot(offsets[None, :] - x, offsets[:, None] - y)


def main():
    water, (rows, cols), pulse = SMALL.water(), SMALL.ring(), ricker_pulse()
    truth = add_ellipse(water, X, Y, RADIUS, RADIUS, FAT_SPEED, SMALL.dx)
    data = scan(truth, rows, cols, pulse, sources=SOURCES)

    found, history = invert(water, data, rows, cols, SOURCES, pulse, distance_from(0, 0) < CLEAR)

    core = distance_from(X, Y) < 0.75 * RADIUS  # away from the blurred edge
    speed = found[core].mean()
    area = (found < (1500 + FAT_SPEED) / 2).sum() * SMALL.dx**2  # past halfway to fat
    radius = np.sqrt(area / np.pi)
    print(f"J fell to {100 * history[-1] / history[0]:.2f}% of where it started")
    for name, value, true, limit, unit in (("Speed", speed, FAT_SPEED, SPEED_LIMIT, "m/s"),
                                           ("Radius", radius * 1e3, RADIUS * 1e3, RADIUS_LIMIT * 1e3, "mm")):
        verdict = "pass" if abs(value - true) <= limit else "FAIL"
        print(f"{name:7} true {true:.1f}, found {value:.1f} {unit} (limit +/-{limit:g}): {verdict}")

    OUTPUT.parent.mkdir(exist_ok=True)
    np.savez(OUTPUT, truth=truth, found=found, history=history)


if __name__ == "__main__":
    main()
