"""Stage 4, steps 7 and 8: the main sweep. How few transmits still measure fat and muscle?

Run `python -m usct.sweep` (about 10 hours), or `python -m usct.sweep report` for the
table of what has finished, or `python -m usct.sweep chart` for the main chart. Everything is saved as it finishes and is not run again,
so after a crash or a closed laptop, run the same command to carry on.

`python -m usct.sweep repeat` (about 4 hours) runs 11, 8 and 4 transmits again with two new
noise draws on every body, and `python -m usct.sweep repeats` prints how they compare.

The bodies, pass mark and settings were frozen before the first run. See step4.md.
"""
import sys
import zlib
from functools import cache
from pathlib import Path

import numpy as np

from usct import budget, compare
from usct.bodies import FAT_SPEED
from usct.ct import ct_thigh_map, load_slice
from usct.ct_thigh import NOISE
from usct.ct_thigh import OUTPUT as CT_RECORDINGS
from usct.measure import finer, measure
from usct.pilot import rebuild, save, scores
from usct.practice import draw_leg
from usct.scanner import THIGH

LEG_MM = (5, 7, 9, 11, 13, 15, 17, 20, 22, 25)  # average fat thickness of the made-up legs
SHAPE_SEED = 2026
# The woman's other leg. The pilot used the leg on the left of slice cvf2060.
CT_LEGS = ("cvf2020", "cvf2120")
BODIES = tuple(f"leg{mm:02}" for mm in LEG_MM) + CT_LEGS
# Thin, thick and real bodies take turns, so a sweep that stops early still says something.
ORDER = ("leg05", "leg20", "cvf2020", "leg11", "leg25", "leg07", "leg15", "leg09", "cvf2120",
         "leg22", "leg13", "leg17")
TRANSMITS = (44, 22, 11, 8, 4)
ALL_FIRE = ("leg05", "leg20", "cvf2020")  # these also run with all 88, at the very end
JOBS = tuple((body, t) for body in ORDER for t in TRANSMITS) + tuple((body, 88) for body in ALL_FIRE)

# Repeats near where FWI breaks. Draw 0 is the main sweep's noise.
REPEAT_DRAWS, REPEAT_TRANSMITS = (1, 2), (11, 8, 4)
REPEATS = tuple((body, t, draw) for draw in REPEAT_DRAWS for body in ORDER for t in REPEAT_TRANSMITS)

# The pass mark: muscle area within 5%, at most 5% mislabeled, and fat area within 5% or
# within 0.5 mm of average fat thickness, whichever allows more.
LIMIT, FAT_SLACK = 5.0, 0.5e-3

CHART = "step4_sweep.png"
METHODS = {"FWI": "#257de0", "Stage 2, tuned": "#f47230", "Stage 2, stage 3's setting": "#00b894"}
RECORDING, RESULT = "data/sweep_{}.npz", "data/sweep_{}_{}.npz"
REPEAT_RESULT = "data/sweep_{}_{}_draw{}.npz"


def leg_shapes():
    """Return {name: arguments for draw_leg()}, at random so that nobody picks easy ones."""
    rng = np.random.default_rng(SHAPE_SEED)
    shapes = {}
    for mm in LEG_MM:
        tall, wide = rng.uniform(0.060, 0.086, 2)
        center = tuple(rng.uniform(-0.004, 0.004, 2))
        bump = (rng.uniform(0.005, 0.025), int(rng.integers(3, 7)))
        shapes[f"leg{mm:02}"] = (mm, tall, wide, center, bump, rng.uniform(0, 360), rng.uniform(0.2, 0.5))
    return shapes


@cache
def true_map(name):
    if name in CT_LEGS:
        hu, pixel = load_slice(name)
        return ct_thigh_map(hu[:, ::-1], pixel, finer(THIGH))
    return draw_leg(*leg_shapes()[name])


def fat_thickness(truth):
    """Return the average fat thickness in meters, as if the body were a round thigh."""
    cell = finer(THIGH).dx ** 2 / np.pi
    skin, fat = (truth != 1500).sum() * cell, (truth == FAT_SPEED).sum() * cell
    return np.sqrt(skin) - np.sqrt(skin - fat)


def fat_limit(truth):
    """Return the largest fat area error that passes, in percent."""
    return max(LIMIT, 100 * FAT_SLACK / fat_thickness(truth))


def passes(score, truth):
    fat, muscle, wrong = score
    return bool(abs(fat) <= fat_limit(truth) and abs(muscle) <= LIMIT and wrong <= LIMIT)


def settings():
    """Return everything that was frozen, as text, so results from other settings never mix."""
    return repr((budget.STAGE2_SETTINGS, budget.MAX_UPDATES, budget.WINDOW, budget.MIN_DROP, budget.QUIET,
                 compare.FIRST_STEP, compare.SKIP, NOISE))


def recordings(name, draw=0):
    """Return the noisy (water, body) recordings, scanning the body if needed.

    Every body and draw has its own noise.
    """
    path = Path(RECORDING.format(name))
    truth = true_map(name)
    if not path.exists():
        print(f"{name}: scanning...", flush=True)
        save(path, dict(clean=measure(truth.astype(np.float32), THIGH).astype(np.float32),
                        shape=zlib.crc32(truth.tobytes())))
    with np.load(path) as saved:
        if saved["shape"] != zlib.crc32(truth.tobytes()):
            raise ValueError(f"{path} was recorded from a different body")
        clean = saved["clean"]
    water = np.load(CT_RECORDINGS)["water_clean"]
    size = NOISE * water[0, THIGH.n_sensors // 2].max()
    rng = np.random.default_rng([SHAPE_SEED, BODIES.index(name)] + [draw] * (draw > 0))
    return [d + rng.normal(0, size, d.shape) for d in (water, clean)]


def result_path(name, transmits, draw=0):
    return Path(REPEAT_RESULT.format(name, transmits, draw) if draw else RESULT.format(name, transmits))


def load(name, transmits, draw=0):
    """Return a saved result, or None if it has not run."""
    path = result_path(name, transmits, draw)
    if not path.exists():
        return None
    with np.load(path) as saved:
        if str(saved["settings"]) != settings():
            raise ValueError(f"{path} was made with other settings")
        return dict(saved)


def report(name, transmits, saved):
    truth, history = true_map(name), saved["history"]
    for method, score in scores(transmits, saved, truth).items():
        fat, muscle, wrong = score
        verdict = "pass" if passes(score, truth) else "FAIL"
        if "given outline" in method:
            verdict = f"({verdict})"  # an extra check, which does not count
        print(f"RESULT {name:8} {transmits:3} {method:27} fat area {fat:+6.1f}%  muscle area {muscle:+6.1f}%  "
              f"mislabeled {wrong:5.1f}%  {verdict}")
    print(f"RESULT {name:8} {transmits:3} {len(history) - 1} updates, {saved['minutes']:.0f} min, "
          f"J is {history[-1] / saved['noise_J']:.3f} times the noise", flush=True)


def main(jobs=None):
    for name, transmits, *draw in jobs or JOBS:
        if load(name, transmits, *draw) is None:
            water, body = recordings(name, *draw)
            print(f"{name}: {transmits} transmits, noise draw {draw[0] if draw else 0}, running FWI...", flush=True)
            save(result_path(name, transmits, *draw),
                 dict(rebuild(transmits, water, body), settings=settings()))
            report(name, transmits, load(name, transmits, *draw))


def compare_repeats():
    """Print FWI's score for every body and noise draw, and how many bodies pass."""
    draws = (0, *REPEAT_DRAWS)
    for transmits in REPEAT_TRANSMITS:
        print(f"FWI, {transmits} transmits: fat area error % (mislabeled %), * fails the pass mark")
        passed, stage2, ran = [0] * len(draws), [0] * len(draws), [0] * len(draws)
        for name in BODIES:
            row = []
            for d, draw in enumerate(draws):
                saved = load(name, transmits, draw)
                if saved is None:
                    row.append(f"{'not run':>16}")
                    continue
                truth = true_map(name)
                all_scores = scores(transmits, saved, truth)
                fat, _, wrong = all_scores["FWI"]
                good = passes(all_scores["FWI"], truth)
                ran[d], passed[d] = ran[d] + 1, passed[d] + good
                stage2[d] += any(passes(all_scores[m], truth) for m in METHODS if m != "FWI")
                row.append(f"{fat:+8.1f} ({wrong:4.1f}){' ' if good else '*'}")
            print(f"  {name:8}" + "".join(row))
        for label, counts in (("FWI", passed), ("stage 2", stage2)):
            print(f"  {label} passes: " + ", ".join(f"draw {d} {n} of {k}" for d, n, k in zip(draws, counts, ran)))


def report_all():
    for name, transmits in JOBS:
        saved = load(name, transmits)
        if saved is not None:
            report(name, transmits, saved)


def chart():
    """Draw fat area error against transmits: the worst body for each method, then FWI on every body."""
    import matplotlib.pyplot as plt

    fat = {}  # method, body, transmits -> fat area error in percent
    for name in BODIES:
        for t in TRANSMITS:
            for method, score in scores(t, load(name, t), true_map(name)).items():
                fat[method, name, t] = score[0]
    ink, soft = "#191919", "#666666"
    line = dict(linewidth=2, marker="o", markersize=8, markeredgecolor="white", markeredgewidth=1.5, zorder=3)
    figure, (left, right) = plt.subplots(1, 2, figsize=(13, 5.6))
    x = np.arange(len(TRANSMITS))

    for method, color in METHODS.items():
        worst = [max(abs(fat[method, name, t]) for name in BODIES) for t in TRANSMITS]
        left.plot(x, worst, color=color, label=method, **line)
    left.axhline(LIMIT, color=soft, linewidth=1.5, dashes=(6, 4), zorder=2)
    left.text(4.2, LIMIT + 1.5, "5%", color=soft, ha="right", va="bottom")
    left.set(ylim=(0, 130), ylabel="Fat area error, either way (%)")
    left.set_title("Worst of the 12 bodies, by method", loc="left", color=ink)
    left.legend(frameon=False, loc="upper left", ncols=3, labelcolor=soft, fontsize=9)

    thin = BODIES[:3]
    for name in BODIES[3:]:
        right.plot(x, [fat["FWI", name, t] for t in TRANSMITS], color="#c2c2c2", linewidth=1.5, zorder=2,
                   label="the other nine, 11 to 25 mm" if name == BODIES[3] else None)
    for name, mm, color in zip(thin, LEG_MM, ("#0f4a96", "#338ced", "#84b9f3")):
        right.plot(x, [fat["FWI", name, t] for t in TRANSMITS], color=color, label=f"{mm} mm of fat", **line)
    for edge in (-LIMIT, LIMIT):
        right.axhline(edge, color=soft, linewidth=1.5, dashes=(6, 4), zorder=2)
        right.text(4.2, edge + 0.3, f"{edge:+.0f}%", color=soft, ha="right", va="bottom")
    right.set(ylim=(-16, 21), ylabel="Fat area error (%)")
    right.set_title("FWI on every body: thin fat is hardest", loc="left", color=ink)
    right.legend(frameon=False, loc="upper left", ncols=2, labelcolor=soft, fontsize=9)

    for ax in (left, right):
        ax.set_xticks(x, TRANSMITS)
        ax.set(xlim=(-0.2, 4.25), xlabel="Transmits out of 88")
        ax.grid(axis="y", color="#e7e7e7", linewidth=1)
        ax.set_axisbelow(True)
        ax.spines[["top", "right", "left"]].set_visible(False)
        ax.spines["bottom"].set_color("#c2c2c2")
        ax.tick_params(colors=soft, length=0)
        ax.xaxis.label.set_color(soft)
        ax.yaxis.label.set_color(soft)
    figure.text(0.01, 0.01, "2D simulation, one noise draw per body, no skin outline given. Thin legs are allowed more "
                "than 5%: 9.6% at 5 mm, 6.9% at 7 mm and 5.5% at 9 mm.", color=soft, fontsize=8.5)
    figure.tight_layout(rect=(0, 0.04, 1, 1))
    figure.savefig(CHART, dpi=150)


if __name__ == "__main__":
    commands = {"": main, "report": report_all, "chart": chart, "repeat": lambda: main(REPEATS),
                "repeats": compare_repeats}
    commands[" ".join(sys.argv[1:])]()
