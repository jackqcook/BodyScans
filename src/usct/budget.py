"""Stage 4: how few transmits still measure fat and muscle? See step4.md."""
import numpy as np

from usct.__main__ import CUTOFF
from usct.bodies import FAT_SPEED, MUSCLE_SPEED
from usct.compare import SKIP

# Stage 2's settings for each number of transmits, chosen by practice.py on three made-up
# practice legs: (LAM, skin finder, LAM if given the true outline). A skin finder is
# the (contrast in m/s, smooth in m, window in degrees) that skin.find_skin() takes.
STAGE2_SETTINGS = {
    88: (1e-4, (20, 0, 15), 10**-4.5),
    44: (1e-4, (20, 0, 15), 1e-6),
    22: (10**-2.5, (10, 3e-3, 15), 1e-6),
    11: (1e-5, (20, 3e-3, 15), 10**-4.5),
    8: (10**-5.5, (20, 3e-3, 15), 10**-4.5),
    4: (10**-3.5, (15, 0, 15), 1e-3),
}

# FWI's skin finder for every number of transmits, chosen by practice_fwi.py.
FWI_SKIN = (25, 1e-3, 15)

# When FWI stops. None of this uses the true map.
MAX_UPDATES = 30  # a safety limit
# Stop once J falls by less than 0.2% over 3 updates. The first try was 2%. On the
# practice thigh with 8 transmits that stopped at 7.0% mislabeled, and carrying on
# reached 3.6%: when few sensors fire, tiny drops in J still move the edges a lot.
WINDOW, MIN_DROP = 3, 0.002
QUIET = 100  # steps (20 us) before any sound reaches the sensors we compare


def evenly_spaced(n_sensors, transmits):
    """Return which sensors fire, evenly spaced around the ring, starting with sensor 0."""
    if transmits < 1 or n_sensors % transmits:
        raise ValueError(f"{transmits} transmits cannot be evenly spaced over {n_sensors} sensors")
    return list(range(0, n_sensors, n_sensors // transmits))


def percent_off(found, true):
    """Return the error in percent of the truth, or nan when there is none to find."""
    return 100 * (found / true - 1) if true else float("nan")


def score_areas(speed, body, truth):
    """Return (fat area error %, muscle area error %, % of the body mislabeled).

    speed, body and truth are on the same grid. `body` is where the method thinks the
    body is, so a skin found in the wrong place counts as an error. Mislabeled cells
    are counted as in skin.score_labels(), as a share of the true body.
    """
    is_fat, is_muscle = body & (speed < CUTOFF), body & (speed >= CUTOFF)
    true_fat, true_muscle = truth == FAT_SPEED, truth == MUSCLE_SPEED
    wrong = (is_fat != true_fat) | (is_muscle != true_muscle)
    return (percent_off(is_fat.sum(), true_fat.sum()),
            percent_off(is_muscle.sum(), true_muscle.sum()),
            100 * wrong.sum() / (true_fat | true_muscle).sum())


def sensors_compared(n_sensors, source):
    """Return which sensors FWI compares when `source` fires, as in compare.fwi_map()."""
    apart = np.abs(np.arange(n_sensors) - source)
    return np.minimum(apart, n_sensors - apart) >= SKIP


def noise_misfit(data, sources):
    """Return the J that noise alone would give, measured from the recordings.

    The noise size comes from the start of each recording, before any sound arrives.
    """
    J = 0
    for source in sources:
        heard = data[source][sensors_compared(data.shape[1], source)]
        J += 0.5 * heard[:, :QUIET].var() * heard.size
    return J


def stopping_rule(noise_J):
    """Return stop(history): has FWI explained all it can?

    It stops when J is down to the noise, because going lower means fitting the noise.
    It also stops when J has nearly stopped falling. One small drop is not enough,
    since a good drop often follows a bad one.
    """
    def stop(history):
        stalled = len(history) > WINDOW and history[-1] > (1 - MIN_DROP) * history[-1 - WINDOW]
        return history[-1] <= noise_J or stalled
    return stop
