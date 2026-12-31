"""Full waveform inversion: how wrong is a speed map, and which way should it change?"""
from concurrent.futures import ThreadPoolExecutor

import numpy as np

from usct.simulate import Unstable, border_mask, laplacian4, simulate


def misfit(simulated, measured, use=None):
    """Return (J, dJ), where J = half the sum of (simulated - measured)^2.

    dJ has one number per sample: how fast J grows if that sample goes up.
    Sensors where `use` is False are ignored.
    """
    difference = simulated - measured
    if use is not None:
        difference = difference * use[:, None]
    return 0.5 * np.sum(difference**2), difference


def run_backward(c, rows, cols, dJ, history, dx=0.6e-3, dt=0.2e-6, pad=100, strength=0.04):
    """Return dJ/dc for one shot: how fast J grows per m/s, for every cell.

    history[k] is the forward wave at step k. The backward wave q starts from
    zero at the LAST step. Every sensor plays its own mismatch dJ into it, last
    sample first. Wherever q meets the forward wave, that cell's speed matters.

    Each line undoes one line of simulate(), in the opposite order. The outer
    two cells on each side always get 0; they are far outside the ring.
    """
    c2dt2 = (np.pad(c, pad, mode="edge") * dt) ** 2
    mask = border_mask(c.shape[0], pad, strength).astype(c.dtype)
    rows, cols = np.asarray(rows) + pad, np.asarray(cols) + pad
    inside = slice(pad, -pad)

    q_now, q_prev = np.zeros_like(mask), np.zeros_like(mask)
    overlap = np.zeros_like(c)
    for k in reversed(range(dJ.shape[1])):
        q = q_now * mask
        overlap += q[inside, inside] * laplacian4(history[k], dx)
        q_now, q_prev = 2 * q + laplacian4(c2dt2 * q, dx) + q_prev * mask, -q
        np.add.at(q_now, (rows, cols), dJ[:, k])
    return overlap * 2 * c * dt**2  # simulate() uses (c * dt)^2, whose slope is 2 * c * dt^2


def misfit_and_gradient(c, measured, rows, cols, source, pulse, use=None, shares=None, **settings):
    """Return (J, dJ/dc) for one shot. Costs about two simulations.

    measured has shape (sensors, steps). Extra settings (dx, dt, pad, strength)
    are used for both the forward and the backward run.

    For sensors between cells, pass rows, cols and shares from geometry.corners(). Each
    sensor is then four cells, which fire, listen and play back in those shares.
    """
    if shares is not None:
        rows, cols = rows.ravel(), cols.ravel()
        source, pulse = 4 * source + np.arange(4), pulse[:, None] * shares[source]
    simulated, history = simulate(c, rows, cols, source, pulse,
                                  snapshot_steps=range(len(pulse)), **settings)
    if shares is not None:
        simulated = (simulated.reshape(*shares.shape, -1) * shares[..., None]).sum(axis=1)
    J, dJ = misfit(simulated, measured, use)
    if shares is not None:
        dJ = (dJ[:, None] * shares[..., None]).reshape(len(rows), -1)
    return J, run_backward(c, rows, cols, dJ, history, **settings)


def total_misfit_and_gradient(c, data, rows, cols, sources, pulse, workers=8, use=None, **settings):
    """Return (J, dJ/dc) added up over every shot. data[i] is the shot from sources[i].
    use[i] says which sensors to compare in that shot; leave it out to compare them all.

    Each worker holds one shot's whole wave history: about 0.7 GB on the 16 cm ring.
    """
    def one_shot(i):
        return misfit_and_gradient(c, data[i], rows, cols, sources[i], pulse,
                                   None if use is None else use[i], **settings)

    with ThreadPoolExecutor(workers) as pool:
        results = list(pool.map(one_shot, range(len(sources))))
    return sum(J for J, _ in results), sum(gradient for _, gradient in results)


def invert(start, data, rows, cols, sources, pulse, allowed, n_updates=20, step=10.0,
           watch=None, stop=None, **settings):
    """Improve the speed map `start` until it explains `data`. Return (map, J after each update).

    Only cells where `allowed` is True can change. `step` is the most any cell may
    change in the first update, in m/s. After that the step sets itself: longer when
    J falls, and halved and retried when J rises or a speed gets too high to simulate. watch(map, J), if given, is called
    after every update. stop(history), if given, can end the run before n_updates.
    """
    c = start.copy()
    J, gradient = total_misfit_and_gradient(c, data, rows, cols, sources, pulse, **settings)
    history = [J]
    downhill = -gradient * allowed
    direction = downhill
    while len(history) <= n_updates and step > 0.01 and not (stop and stop(history)):
        trial = c + step * direction / np.abs(direction).max()
        try:
            trial_J, gradient = total_misfit_and_gradient(trial, data, rows, cols, sources, pulse, **settings)
        except Unstable:
            trial_J = np.inf
        if trial_J >= J:  # stepped too far, so go back and try half as far
            step /= 2
            continue
        c, J = trial, trial_J
        history.append(J)
        if watch:
            watch(c, J)
        print(f"update {len(history) - 1:2}: J = {J:.4g}, step {step:.1f} m/s", flush=True)
        # Conjugate gradient: keep some of the last direction, so steps do not zigzag.
        previous, downhill = downhill, -gradient * allowed
        keep = max(0, np.sum(downhill * (downhill - previous)) / np.sum(previous**2))
        direction = downhill + keep * direction
        if np.sum(direction * downhill) <= 0:  # no longer downhill, so start afresh
            direction = downhill
        step *= 1.5
    return c, history
