"""Find the skin by its edge, without knowing how fast sound travels in fat.

skin.find_skin() calls anything 25 m/s from water "skin". That is halfway to fat at exactly
1450 m/s, so it cuts into fat that is a little faster. This finder never uses fat's speed:

1. Look along 360 directions, and score every distance by how much the speed drops there, going
   from outside to inside. Anything that is not water farther out counts against it.
2. Pick the smooth closed loop with the best total score. A speck in the water cannot win,
   because the loop would have to jump out to it and back.
3. Straighten the map along that loop and average neighboring directions, to quiet the noise.
4. Read off the fat speed just inside the loop, and put the skin halfway from water to that.

It assumes water at 1500 m/s outside, one body that covers the center, and fat under all the skin.
"""
import numpy as np

from usct.compare import offsets

DIRECTIONS = 360
JUMP = 4  # the most steps the loop may move between neighboring directions
CAP = 40  # m/s. A bigger drop earns no more, so the edge from muscle to deeper fat cannot win
QUIET = 12  # m/s. Smaller wiggles in the water are free
MARGIN = 2.5e-3  # meters around the loop that may be part of the edge itself
DEEP = 5e-3  # how far inside the loop to look for fat, in meters


def along_rays(speed, fine, clear):
    """Return the speed at (direction, distance), with distances half a cell apart."""
    angles = np.arange(DIRECTIONS)[:, None] * 2 * np.pi / DIRECTIONS
    away = np.arange(0, clear / fine.dx, 0.5)
    y, x = fine.n // 2 + away * np.sin(angles), fine.n // 2 + away * np.cos(angles)
    i, j = np.floor(y).astype(int), np.floor(x).astype(int)
    a, b = y - i, x - j
    return ((1 - a) * (1 - b) * speed[i, j] + a * (1 - b) * speed[i + 1, j]
            + (1 - a) * b * speed[i, j + 1] + a * b * speed[i + 1, j + 1])


def edge_score(rays, step, reach, price):
    """Score every distance: the drop in average speed over `reach` meters either side of it,
    minus `price` for each m/s and mm of anything that is not water farther out."""
    n, k = rays.shape[1], round(reach / step)
    total = np.cumsum(np.pad(rays, ((0, 0), (1, 0))), axis=1)
    here = np.arange(n)
    low, high = np.maximum(here - k, 0), np.minimum(here + k, n)
    inside = (total[:, here] - total[:, low]) / np.maximum(1, here - low)
    outside = (total[:, high] - total[:, here]) / (high - here)
    odd = np.maximum(np.abs(rays - 1500) - QUIET, 0)
    farther = np.cumsum(odd[:, ::-1], axis=1)[:, ::-1] * step * 1e3
    skip = round(MARGIN / step)
    farther = np.pad(farther, ((0, 0), (0, skip)))[:, skip:]
    return np.clip(outside - inside, -CAP, CAP) - price * farther


def best_loop(score, stiff):
    """Return the distance index in each direction that gives the best total score.

    Moving s steps between neighbors costs stiff * s**2. This is dynamic programming: for
    every distance, remember the best way to get there, then walk back from the end. It goes
    around three times and keeps the middle one, so that the loop closes.
    """
    turns = np.vstack([score] * 3)
    best, came_from = turns[0], np.zeros(turns.shape, int)
    here = np.arange(score.shape[1])
    moves = np.arange(-JUMP, JUMP + 1)
    for t in range(1, len(turns)):
        before = here + moves[:, None]
        real = (before >= 0) & (before < len(here))
        options = np.where(real, best[np.clip(before, 0, len(here) - 1)], -np.inf) - stiff * moves[:, None] ** 2
        choice = options.argmax(axis=0)
        came_from[t] = here + moves[choice]
        best = options[choice, here] + turns[t]
    loop = [int(best.argmax())]
    for t in range(len(turns) - 1, 0, -1):
        loop.append(came_from[t, loop[-1]])
    return np.array(loop[::-1])[len(score) : 2 * len(score)]


def neighbors(values, reach):
    """Return each direction's values with those of `reach` directions either side."""
    n = len(values)
    return values[(np.arange(n)[:, None] + np.arange(-reach, reach + 1)) % n]


def sharpen(rays, loop, step, flat, pool):
    """Return the skin's distance in steps: halfway from water to the fat just inside the loop.

    `flat` is how many degrees of neighbors to average (a standard deviation), and `pool` how
    many degrees either way share a fat speed.
    """
    deep, margin = round(DEEP / step), round(MARGIN / step)
    from_loop = np.arange(-deep, margin + 1)
    columns = np.clip(loop[:, None] + from_loop, 0, rays.shape[1] - 1)
    straight = np.take_along_axis(rays, columns, axis=1)
    if flat:
        weights = np.exp(-0.5 * (np.arange(-3 * flat, 3 * flat + 1) / flat) ** 2)
        straight = np.einsum("w,dwr->dr", weights / weights.sum(), neighbors(straight, 3 * flat))
    fat = np.median(neighbors(straight[:, : deep + 1].min(axis=1), pool), axis=1)
    halfway = (1500 + fat) / 2
    # Come in from the water to the first place that is slower than halfway.
    slow = straight[:, deep - margin :] <= halfway[:, None]
    k = np.where(slow.any(axis=1), slow.shape[1] - 1 - slow[:, ::-1].argmax(axis=1), 0)
    each, last = np.arange(len(loop)), slow.shape[1] - 1
    edge = straight[:, deep - margin :]
    inner, outer = edge[each, k], edge[each, np.minimum(k + 1, last)]
    between = np.where(outer > inner, (halfway - inner) / np.where(outer > inner, outer - inner, 1), 0)
    skin = loop - margin + k + np.clip(between, 0, 1)
    return np.median(neighbors(skin, 3), axis=1)


def find_edge(speed, fine, clear, reach=3.5e-3, price=0.1, stiff=2, flat=10, pool=45):
    """Return a True/False map of the body, like skin.find_skin(), from a map on the fine grid.

    The settings were chosen by tune_edge.py on practice legs, then frozen. See step4.md.
    """
    step = fine.dx / 2
    rays = along_rays(speed, fine, clear)
    skin = sharpen(rays, best_loop(edge_score(rays, step, reach, price), stiff), step, flat, pool) * step
    away = offsets(fine.n, fine.dx)
    angle = np.arctan2(away[:, None], away[None, :]) % (2 * np.pi)
    around = np.arange(DIRECTIONS + 1) * 2 * np.pi / DIRECTIONS
    return np.hypot(away[:, None], away[None, :]) <= np.interp(angle, around, np.append(skin, skin[0]))
