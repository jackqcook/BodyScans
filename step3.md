# Stage 3: a sharp reconstruction

**Goal:** replace straight lines with real wave physics, and beat stage 2 on the
same noisy data. Finish by Jan 31, 2027.

This method is called **full waveform inversion (FWI)**. If it still fails on the
thigh by Feb 7, the plan says to run the budget study with stage 2 alone and come
back to FWI later.

## The idea

Stage 2 kept one number from each recording: the time shift. It also pretended
sound travels in thin lines. That put the fat ring outside the skin.

FWI uses the whole recording and the real wave:

1. **Guess** a speed map.
2. **Simulate** the scan through that guess.
3. **Compare** the simulated recordings with the measured ones.
4. **Work out** how to change every cell so they match better.
5. **Update** the map, and repeat until the recordings match.

Step 4 is the clever part. There are thousands of cells, and testing them one at
a time would take thousands of scans. The **adjoint method** gets the answer for
every cell at once, for the cost of about two scans.

## Two traps to avoid

**Grading your own homework.** If the same simulator on the same grid makes the
"measured" data and the reconstruction, its errors cancel and the result looks
better than it is. So make the measured data on a finer grid. Our 0.6 mm sensor
positions also land exactly on a 0.3 mm grid, so no sensor has to move.

**An unfair race.** The stage 2 recordings were made on the 0.6 mm grid. Once the
new data exists, rerun stage 2 on it, so both methods get identical recordings.

## Derive these yourself

On paper, in order, with answers in `NOTES.md`. Ask for a hint before the answer.

### 1. The misfit (before step 3)
Write one number, J, that says how badly the simulated recordings p match the
measured ones d, adding over all shots, sensors and time steps. What is its
derivative with respect to one recorded sample of p?

### 2. The brute-force cost (before step 4)
To find how J depends on each cell, you could nudge every cell and rescan. A scan
takes about 20 seconds. How long would one update take for a 330 x 330 map?

### 3. The adjoint gradient (before step 4)
This is the most important derivation in the project. Use m = 1/c^2, so the wave
equation is

    m * d2p/dt2 - laplacian(p) = source

- Nudge m by a small dm. The wave changes by a small dp. Write the equation for dp
  and drop anything with two small terms multiplied together. What acts as its source?
- Write the change in J using dp and your answer to derivation 1.
- Bring in a second field q, multiply the dp equation by it, and integrate over
  space and time. Use integration by parts to move the derivatives from dp to q.
- Choose the equation for q so that dp disappears. What drives q, and where?
- p starts from zero at the beginning. Which end does q have to be zero at? That
  is why q runs **backward in time**.
- What is left is the gradient, in terms of p and q.

### 4. Cycle skipping (before step 6)
FWI can match the wrong peak of the wave if the starting guess is off by more than
half a period.
- What is half a period at 100 kHz?
- Our largest time shift from water was about 2.9 us. Is water a safe start?
- The pulse also contains frequencies up to about 160 kHz. Is it safe there too?
- How wide could an all-muscle disk get before a water start fails at 100 kHz?

### 5. How sharp can it get? (before choosing frequencies)
FWI can resolve detail down to about half a wavelength.
- Work that out for 100 kHz. Compare it with stage 2's 49 mm blur, and with a
  10 mm fat layer.
- From stage 2, 5% fat error needs the boundary within about 0.5 mm. Does that need
  0.5 mm resolution, or can you locate an edge more finely than you can resolve it?
- What would a higher frequency cost in cells and time steps?

### 6. Many maps, same data (before trusting the map)
Think of two different speed maps that would give almost the same recordings. What
extra assumption would let you choose between them?

## Decisions that are yours

Write each choice and a one-line reason in `NOTES.md`.

- [ ] **Starting map.** Water, or the stage 2 map? The plan's main experiment
      compares both, so try both eventually. Which first?
- [ ] **Frequencies.** Low first and then higher is the usual way to avoid cycle
      skipping. Which bands?
- [ ] **When to stop.** Pick a rule that does not use the true answer, such as
      stopping once the mismatch is about the size of the noise.
- [x] **Skin outline: none.** FWI finds the skin itself, knowing only that there is
      water within 1 cm of the sensors. That beats an outline that is 2 mm wrong.
      Stage 2 is scored without one too.
- [x] **Ring size: 70 cm,** big enough for a torso. This is the diameter the press
      reports for Midjourney's scanner; their own page could not be checked. Both
      sizes are in `src/usct/scanner.py`: `TORSO` for realistic bodies, and `SMALL`
      (16 cm) for debugging the gradient.
- [ ] **Bone in the CT slice.** Real thighs have a femur, but bone breaks this simple
      model. Replacing it with muscle at first is fine if you say so.
- [x] **What counts as winning.** Written before FWI was run on the thigh. FWI wins
      only if both hold:
      1. **Right tissue in the right place:** the share of the thigh given the wrong
         label is at most half of stage 2's, on every noise draw.
      2. **Right final number:** the fat percentage is off by less than 1 point on
         average, ignoring plus or minus.

      Both methods get the same recordings, skin outline and 1515 m/s cutoff, and are
      scored on the same 0.3 mm true map. Noise draws 1, 2 and 3 count. Draw 0 is for
      practice: choose FWI's settings there, then freeze them. Speed-map error is
      reported but does not decide. Step 8 reuses the same rule and settings.

## Build order

One function at a time, as before.

**Get the simulator ready**
1. [x] Sharper Laplacian (4th order) and a better border, then rerun the stage 1 tests.
   The border is now 100 cells at strength 0.04 (it was 60 at 0.05), because the
   sharper Laplacian pushed the worst edge echo to 3.36%. The largest stable dt is
   now sqrt(3/8) * dx / c
2. [x] Measured data from a finer grid, with noise, then rerun stage 2 on it.
   Run `python -m usct.measure` (about 6 minutes). **The number to beat:** stage 2
   reads 32.4% fat on the saved recordings, and the truth is 30.5%. Over 10 noise
   draws its error is +2.0 points on average, with a spread (SD) of 0.6.
   Even in plain water the 0.6 mm simulator differs from this data by up to 5.4%
   of the peak, so the mismatch will not fall all the way to the noise

**Get the gradient right**

3. [x] The misfit J: `misfit()` in `src/usct/fwi.py`
4. [x] The adjoint gradient for one shot: `run_backward()`. See `notebooks/04_gradient.ipynb`
5. [x] **Test it against finite differences. Do not go further until this passes.**
   It matches at five cells to about 1 part in a million (the limit was 1%)

**Invert, easiest first**

6. [x] One small disk, no noise: `python -m usct.recover_disk` (about 6 minutes), then
   `notebooks/05_recover_disk.ipynb`. From a water start, 16 shots and 20 updates
   found 1450.2 m/s (true 1450, limit 10) and a 20.0 mm radius (true 20, limit 2).
   The same simulator made the data and the guess, so this is a best case
7. [x] The round thigh, with noise, compared with stage 2: `python -m usct.compare`
   (about 25 minutes). **FWI wins on all three draws.** It mislabels 0.5 to 0.6% of
   the thigh, against 3.5 to 3.8%, and its fat percentage is off by 0.6 points,
   against 3.1. Settings: water start, all 64 shots, full pulse, 12 updates
   **Checked afterwards:** limiting stage 2 to the skin outline, as FWI was, does not
   help it (3.7 to 5.4% mislabeled). But stage 2 was never tuned. With 10 times more
   smoothing (LAM = 1e-3) it mislabels only 1.1 to 1.4%, and its fat percentage is
   within 0.4 points, closer than FWI's. Its speed map is still far worse (28 m/s
   average error, against 6.5). That setting was found by looking at the true answer
   for this one body, so step 8 must test both LAM values on every fat thickness
8. [x] The 0, 5, 10 and 20 mm fat thighs that exposed stage 2: `python -m usct.fat_layers`
   (about 30 minutes, one noise draw each). FWI is off by 0.0, 0.8, 0.6 and 0.5 fat
   points. The better of two stage 2 settings is off by 0.0, 12.0, 0.2 and 2.7.
   Against that better stage 2, FWI passes the rule at 0 (a tie), 5 and 20 mm, and
   narrowly fails at 10 mm (0.6% mislabeled, against 1.1%)
   **Skin outline** (`python -m usct.skin`, 10 mm fat, one noise draw): with no outline,
   FWI mislabels 0.9% and reads 0.6 points high, about as good as with the true one.
   An outline 2 mm too small or too big fails (7.4% and 7.2% mislabeled, fat off by
   -3.9 and +4.8 points)
9. [x] A thigh slice from CT: `python -m usct.ct_thigh` (about 30 minutes). Visible Human
   slice cvf2060 at real size in a 22 cm ring, no outline, one noise draw. **FWI passes.**
   It mislabels 2.9%, against 8.6% for the better stage 2, and reads 50.2% fat
   (true 49.8%). Speed error is 9.3 m/s, against 23.8 or more. Bone and marrow were
   replaced with muscle, and skin was counted as fat

Debug on a small grid with a few shots. The full problem costs at least two scans
per update, so at today's speed 50 updates would take most of an hour or more. The
gradient also needs the whole wave history of each shot, so watch memory.

## Tests

1. **Accuracy:** the stage 1 tests still pass, with the same limits or tighter.
2. **No mismatch, no change:** if the guess is the true map and the data came from
   the same grid without noise, J is 0 and the gradient is 0.
3. **The gradient check:** pick a few cells, nudge each one, and compare the change
   in J with the gradient. Choose the tolerance first; 1% is a sensible start.
4. **The step check:** a small step against the gradient makes J smaller.
5. **Known disk:** FWI recovers a disk's speed and size within limits you set first.

If test 3 fails, look for these first: a wrong sign, q not reversed in time, the
border handled differently in the two simulations, or a missing dt or dx.

## Done when

- [x] The gradient matches finite differences
- [x] FWI beats stage 2 on the same noisy data, by the margin you wrote down
- [ ] It holds up on the thin and thick fat layers, not only the 10 mm one
- [x] It has been run on a CT thigh slice, and you can say how well it did
- [ ] You can derive the adjoint gradient on a blank page and say why q runs
      backward in time
- [ ] `NOTES.md` has your predictions, the results and where it fails

## Read first

Ali et al., 2024, ring-array FWI on real breast data. Write your five lines: the
question, the method, the main number, the weakest assumption, and what you would
test next. Look for their starting map, their frequencies and how they stop.

## Leave for later

Bone physics, sound absorption, 3D, neural networks, and cutting the number of
transmits. That last one is stage 4.
