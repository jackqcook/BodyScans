"""Build step 9: stage 2 against FWI on a real thigh shape, with no skin outline.

Run `python -m usct.ct_thigh` (about 35 minutes). It scans CT slice cvf2060 on the
finer grid in the 22 cm ring, adds noise, and applies step3.md's rule. FWI's
settings are the frozen ones in compare.py.
"""
import numpy as np

from usct.__main__ import CELL, LAM, NOISE
from usct.bodies import FAT_SPEED
from usct.compare import fwi_map, onto_fine_grid, stage2_map
from usct.ct import ct_thigh_map, load_slice
from usct.fat_layers import fwi_passes
from usct.measure import finer, measure
from usct.scanner import THIGH
from usct.skin import find_skin, score_labels

SLICE, DRAW = "cvf2060", 1
LAMS = (LAM, 10 * LAM)
CLEAR = THIGH.radius - 0.01  # all we know: water within 1 cm of the sensors
OUTPUT = f"data/stage3_ct_{SLICE}.npz"


def add_noise(water_clean, thigh_clean):
    """Return noisy (water, thigh) recordings and the noise size, as in measure.py."""
    size = NOISE * water_clean[0, THIGH.n_sensors // 2].max()
    rng = np.random.default_rng(DRAW)
    return *(d + rng.normal(0, size, d.shape) for d in (water_clean, thigh_clean)), size


def compare(truth, water_data, thigh_data):
    """Run both methods, print the scores, and return (stage 2 maps, FWI map, J history)."""
    fine = finer(THIGH)
    outline = truth != 1500
    true_fat = 100 * np.mean(truth[outline] == FAT_SPEED)
    stage2s = [stage2_map(thigh_data, water_data, lam, THIGH) for lam in LAMS]
    fwi, history = fwi_map(thigh_data, radius=CLEAR, scanner=THIGH)

    names = [f"Stage 2, LAM {lam:.0e}" for lam in LAMS] + ["FWI"]
    maps = [onto_fine_grid(m, CELL, fine) for m in stage2s] + [onto_fine_grid(fwi, THIGH.dx, fine)]
    print(f"True fat: {true_fat:.1f}%")
    for case in ("no outline", "true outline"):
        scores = [score_labels(m, outline if case == "true outline" else find_skin(m, fine, CLEAR), truth)
                  for m in maps]
        for name, (wrong, fat, error) in zip(names, scores):
            print(f"RESULT {case:13} {name:20} mislabeled {wrong:5.1f}%  fat {fat:5.1f}% "
                  f"({fat - true_fat:+.1f} points)  speed error {error:.1f} m/s")
        verdict = "passes" if fwi_passes(scores[-1], scores[:-1], true_fat) else "FAILS"
        print(f"RESULT {case:13} FWI {verdict}{'' if case == 'no outline' else ' (extra check, does not count)'}")
    return stage2s, fwi, history


def main():
    fine = finer(THIGH)
    truth = ct_thigh_map(*load_slice(SLICE), fine)
    print("Scanning water, then the CT thigh, on the 0.3 mm grid...", flush=True)
    clean = [measure(c.astype(np.float32), THIGH) for c in (fine.water(), truth)]
    np.savez(OUTPUT, truth=truth, water_clean=clean[0], thigh_clean=clean[1])

    water_data, thigh_data, noise_size = add_noise(*clean)
    stage2s, fwi, history = compare(truth, water_data, thigh_data)
    print(f"RESULT final J {history[-1]:.2f}; noise alone gives about "
          f"{0.5 * noise_size**2 * 88 * (88 - 15) * THIGH.n_steps:.2f}", flush=True)
    np.savez(OUTPUT, truth=truth, water_clean=clean[0], thigh_clean=clean[1], noise_size=noise_size,
             stage2=stage2s, fwi=fwi, history=history)


if __name__ == "__main__":
    main()
