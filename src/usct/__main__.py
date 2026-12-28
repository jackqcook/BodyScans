"""Stage 2, body to fat percentage. Run with: python -m usct"""
from pathlib import Path

import numpy as np

from usct.bodies import FAT_SPEED, MUSCLE_SPEED, fat_percent, thigh_map
from usct.geometry import ring_positions, water_map
from usct.scan import scan
from usct.simulate import ricker_pulse
from usct.tomography import label_tissue, ray_matrix, solve_map
from usct.travel_time import time_shifts

DX, CELL, DIAMETER = 0.6e-3, 5e-3, 0.12
NOISE, SEED, LAM, CUTOFF = 0.05, 0, 1e-4, 1515.0
OUTPUT = Path("data/stage2_thigh.npz")


def report(thigh, dx, water_data, thigh_data):
    """Run stage 2 on the recordings, print it beside the truth, return its speed map.

    thigh is the true map, with cells of size dx. It is used for grading only.
    """
    rows, cols = ring_positions()
    center = water_map().shape[0] // 2
    A, i, j = ray_matrix((cols - center) * DX, (rows - center) * DX, CELL)
    speed = solve_map(A, time_shifts(thigh_data, water_data)[i, j], LAM)
    labels = label_tissue(speed, DIAMETER / 2, CELL, CUTOFF)
    truth = (thigh == FAT_SPEED, thigh == MUSCLE_SPEED)

    print(f"{'':12}{'true':>10}{'measured':>10}{'error':>9}")
    for name, true, found in zip(("Fat area", "Muscle area"), truth, labels):
        true_cm2, found_cm2 = true.sum() * dx**2 * 1e4, found.sum() * CELL**2 * 1e4
        print(f"{name:12}{true_cm2:6.1f} cm2{found_cm2:6.1f} cm2{100 * (found_cm2 / true_cm2 - 1):+8.1f}%")
    true_fat, found_fat = fat_percent(*truth), fat_percent(*labels)
    print(f"{'Fat percent':12}{true_fat:9.1f}%{found_fat:9.1f}%{found_fat - true_fat:+7.1f} points")
    print("The skin outline was given, not measured.")
    return speed


def main():
    water, (rows, cols), pulse = water_map(), ring_positions(), ricker_pulse()
    thigh = thigh_map(water, DIAMETER)

    print("Scanning water, then the thigh (about 40 seconds)...")
    clean = [scan(c, rows, cols, pulse) for c in (water, thigh)]
    noise_size = NOISE * clean[0][0, 32].max()  # share of the pulse height at sensor 32
    rng = np.random.default_rng(SEED)
    water_data, thigh_data = (d + rng.normal(0, noise_size, d.shape) for d in clean)

    speed = report(thigh, DX, water_data, thigh_data)

    OUTPUT.parent.mkdir(exist_ok=True)
    np.savez(OUTPUT, water=water_data.astype(np.float32), thigh=thigh_data.astype(np.float32), speed=speed)
    print(f"Saved the noisy recordings and the map to {OUTPUT}")


if __name__ == "__main__":
    main()
