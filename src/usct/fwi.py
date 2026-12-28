"""Full waveform inversion: how wrong is a speed map, and which way should it change?"""
import numpy as np

from usct.simulate import border_mask, laplacian4, simulate


def misfit(simulated, measured):
    """Return (J, dJ), where J = half the sum of (simulated - measured)^2.

    dJ has one number per sample: how fast J grows if that sample goes up.
    """
    difference = simulated - measured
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
    mask = border_mask(c.shape[0], pad, strength)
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


def misfit_and_gradient(c, measured, rows, cols, source, pulse, **settings):
    """Return (J, dJ/dc) for one shot. Costs about two simulations.

    measured has shape (sensors, steps). Extra settings (dx, dt, pad, strength)
    are used for both the forward and the backward run.
    """
    simulated, history = simulate(c, rows, cols, source, pulse,
                                  snapshot_steps=range(len(pulse)), **settings)
    J, dJ = misfit(simulated, measured)
    return J, run_backward(c, rows, cols, dJ, history, **settings)
