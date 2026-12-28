# Project: 2D ultrasound tomography from scratch

I'm building a ring-array ultrasound CT simulator and, later, a full waveform
inversion (FWI) solver. The research question is where FWI fails as the body
grows from breast to torso size, and what fixes it.

This session is STAGE 1 ONLY: simulate one pulse crossing a ring of sensors in
plain water. Do not add gradients, inversion, neural networks, GPU code or a UI.

## How to work with me
I need to understand every line, so act as a tutor and pair programmer.
1. First create NOTES.md with the blanks listed below. Then stop until I have
   filled in my predictions. Don't reveal the answers.
2. Write one function at a time, under 40 lines. Explain it briefly, then wait
   for my OK before the next one.
3. If a test fails, tell me what you see and give me a hint before fixing it.
4. Never loosen a test or change a parameter to make something pass without
   asking me.
5. Before each commit, ask me to explain the change in my own words.

## Physics
(1/c^2) d2p/dt2 - laplacian(p) = source
- c(x) is sound speed and p is pressure.
- Use second-order central differences in time and a 5-point Laplacian in space.
- Ask me to derive the update for p_next before you write it.

## Parameters
| Item | Value |
|---|---|
| Grid | 330 x 330 cells, dx = 0.6 mm |
| Sound speed | 1500 m/s everywhere |
| Time step | 0.2 microseconds, 800 steps |
| Pulse | Ricker, 100 kHz, peak delayed by 1.5 / freq |
| Ring | 64 sensors, radius 8 cm, centered, snapped to the nearest cell |
| Source | Sensor 0; sensor 32 is directly opposite |
| Absorbing border | 60 extra cells padded OUTSIDE the grid on each side |

For the border, multiply p_now and p_next by exp(-0.05 * depth^2) every step,
where depth goes from 0 at the inner side to 1 at the outer edge.

## Files
- pyproject.toml: installable package `usct`, Python 3.10+, numpy, matplotlib,
  with pytest and jupyter as dev extras
- src/usct/geometry.py: water map, ring positions, distance
- src/usct/simulate.py: pulse, laplacian, border, simulate
- tests/test_stage1.py
- notebooks/01_first_pulse.ipynb: plots only, no solver code
- NOTES.md, .gitignore

simulate() returns an array of shape (n_sensors, n_steps), plus optional
snapshots of the wavefield. Use NumPy only, with no Python loops over pixels.

## Tests that must pass
1. Laplacian: a constant field gives 0, and x^2 + y^2 gives 4, at interior cells.
2. Speed: put two sensors 133 and 266 cells from a source, on the same row.
   Find each peak with parabolic interpolation. Extra distance / extra time must
   be within 0.5% of 1500 m/s. (Comparing two sensors cancels the pulse delay.)
3. Edge echoes: compare with the same run on a 660 x 660 grid. For every sensor
   except 0, the max difference must be under 3% of that sensor's peak.
4. Reciprocity: swap a source and a receiver, both well inside the grid. The two
   recordings must match to within 1e-6 of the peak.
5. Stability: simulate() raises ValueError if dt > dx / (c_max * sqrt(2)).

## Notebook plots
1. Four wavefield snapshots with the ring overlaid
2. Sensor number vs. time, with each row scaled to its own peak
3. The trace at sensor 32, with its peak time printed

## NOTES.md blanks for me
Predictions: the update equation; largest stable dt; travel time to sensor 32;
peak time there including the pulse delay; a sketch of the sensor vs. time plot.

Break it on purpose (predict, then run): dt = 0.3 microseconds with the check
disabled; border strength 0; pulse at 300 kHz.

## Done when
All tests pass, the notebook runs top to bottom, NOTES.md is filled in by me,
and I have explained the p_next line from memory.

Start with NOTES.md, then wait for me.