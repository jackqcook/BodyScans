# Stage 4: how little data is enough?

**Goal:** find the smallest scan that still measures fat and muscle, and what breaks
first below it. Finish by Feb 21, 2027.

This is the main experiment of the whole project. Stages 1 to 3 built the tool. Stage 4
uses it to answer a question.

## What we are doing, in plain words

In stage 3, all 88 sensors took a turn firing while every sensor listened. One firing is
called a **transmit**. FWI then measured fat well: 50.2% where the truth was 49.8%.

But every transmit costs something. The scanner has to wait for the sound to cross, and
the computer has to simulate it twice for every update. So:

1. Keep the body, the ring and the noise the same.
2. Use only some of the transmits: 88, then 44, 22, 11, 8 and 4, evenly spaced.
3. Rebuild the map each time and measure the error.
4. Find where the error crosses the pass mark. That is the **breaking point**.
5. Repeat on many bodies, so it is a finding and not one lucky thigh.

The result is one sentence with a number in it: "**X transmits keep fat and muscle area
within 5%, and below that, Y breaks first.**"

Stage 3 asked "does FWI work?" Stage 4 asks "how much of it do you need?"

### Why anyone would care

The project plan says Midjourney's scan takes 20+ minutes, with a goal of 60 seconds. If
far fewer transmits are enough, that could help. We do not know from outside whether
transmits are what limits them, so ask, and do not claim it.

## Where we start

With every transmit used, FWI is already inside 5% on every body we tried:

| Body | Fat area error | Muscle area error |
|---|---|---|
| Round, 5 mm fat | **+4.7%** | -0.9% |
| Round, 10 mm fat | +2.0% | -0.9% |
| Round, 20 mm fat | +0.8% | -1.0% |
| CT thigh, no outline | +1.0% | -0.9% |

The round thighs in this table were given the skin outline. Two warnings:

- **Thin fat has almost no room left.** At 5 mm the error is 4.7% before we remove
  anything, so thin layers will probably break first.
- **Area error can hide mistakes.** Tuned stage 2 gets +4.6% on the CT thigh, which
  passes, while mislabeling 8.6% of it. Always report the mislabeled share too.

## Before you run anything

**Spend a few hours on a literature check.** Search for body composition with ultrasound
tomography, and for FWI with few transmits. If someone has done this, reproduce it and
extend it. Read the Caltech whole-body paper and the QT Imaging leg paper.

## Derive these yourself

On paper, with answers in `NOTES.md`. Ask for a hint before the answer.

### 1. How many transmits should it take? (before the pilot)
Waves from neighboring transmits hit the edge of the body at slightly different places.
Suppose those places must be no more than half a wavelength apart.
- What is the circumference of a body of radius R? How many half wavelengths fit around it?
- Work it out for the CT thigh (R about 88 mm) at 100 kHz.
- All 88 sensors still listen, and FWI uses the whole wave. Do you expect to need more or
  fewer transmits than that? **Write your predicted breaking point down.**

### 2. What does 5% mean for each body? (before setting the pass mark)
Use the boundary formula from `step2_explained.pdf`, section 9.
- How far can the inner edge move before fat area is 5% off, for 5, 10 and 20 mm of fat?
- Is one percentage fair to all three? What could you use for thin layers?

### 3. Fewer transmits, more noise (before the pilot)
Averaging N independent measurements shrinks random error like 1 / sqrt(N).
- Going from 88 transmits to 22, how much larger does the random part get?
- Does the +0.5 to +0.8 point bias from stage 3 change? Why not?

### 4. What does a transmit cost? (before choosing the budget axis)
- Sound takes about 0.2 ms to cross and be recorded. How long do 88 transmits take?
- Is that anywhere near 20 minutes? What else might be slow in a real scan?
- If the frequency doubles, cells and time steps must both halve in size. By how much does
  the computing grow in 2D?

### 5. Sensors in the wrong place (before the sensor-error runs)
- If a sensor is 0.5 mm from where you think it is, how wrong is its timing?
- Compare that with the thigh's largest shift, 3.6 us. Does it matter?

## Decisions that are yours

Write each choice and a one-line reason in `NOTES.md`, **before the full sweep**.

- [x] **Pass mark.** The plan says fat area and muscle area both within 5%. Suggested
      addition: at most 5% mislabeled, so canceling mistakes cannot pass. (FWI scored
      2.9% on the CT thigh with every transmit.)
- [x] **Breaking point.** Suggested: the fewest transmits where **every** body passes, and
      where every larger number passes too. Report the worst body, not only the average.
- [x] **When FWI stops.** 12 updates was chosen with all transmits. Fewer transmits may
      need more or fewer. Use a rule that does not need the true answer, such as stopping
      when J reaches the noise level or stops falling. Then use it for every run.
- [x] **Bodies.** At least 10. See the warning below.
- [x] **Methods.** The plan compares travel time alone, FWI from water, and FWI starting
      from the travel-time map.
- [x] **Bone.** Keep it as muscle for the main sweep, or include it? Suggested: muscle for
      the sweep, then one separate test with bone.

### A warning about bodies

We have CT slices from **two people**. Slices 2 cm apart in the same leg are not
independent bodies. Six of the woman's slices (2020 to 2120) fit the 22 cm ring, on two legs
each, so that is 12 shapes. But they are from one person, and **all of them are 49 to 51%
fat**, so they barely test different bodies. The man's thighs are leaner, but over 20 cm
wide, so they need a bigger ring. To claim "several bodies" we need more people, more made-up shapes,
or both, and the write-up must say which.

## Build order

**Get ready**
1. [x] Let `stage2_map` and `fwi_map` use only some transmits, with `sources=`. Using all of
   them gives exactly the stage 3 result.
2. [x] Score fat area and muscle area in percent, beside the mislabeled share:
   `score_areas()` in `src/usct/budget.py`.
3. [x] A rule for when to stop: `stopping_rule()` in `src/usct/budget.py`. FWI stops when J
   reaches the noise level, or falls by less than 0.2% over 3 updates, or after 30 updates.
   The first try, 2%, stopped too early when few sensors fired.
4. [x] Tune stage 2 as hard as FWI: `python -m usct.practice` chooses its smoothing and skin
   finder for each number of transmits, on three made-up legs (6, 14 and 24 mm of fat on
   average, off-center, with uneven fat). The choices are frozen in `STAGE2_SETTINGS`.
   **Even tuned, and with every transmit, its worst error averages 31% without an outline**
   (22% with it), because it draws the fat ring in the wrong place.

**Pilot, on one CT thigh**

5. [x] Run 88, 44, 22, 11, 8 and 4 transmits: `python -m usct.pilot`. No prediction was
   written down before it ran. See "What the pilot showed" below.
6. [x] Fix anything the pilot shows is wrong. **Then write down the pass mark, the bodies and
   the settings, and freeze them.**
   - [x] Skin finder: specks in the water passed for skin. It now blurs the map by 1 mm and
     takes the median over 15 degrees each way. `python -m usct.practice_fwi` chose this on the
     practice thighs.
   - [x] Stage 2's tuning did not carry over from round thighs to a real leg, so it is now
     tuned on made-up legs. FWI's skin finder was chosen on the round ones and not changed.
   - [x] Check the frozen skin finder on the made-up legs: `python -m usct.practice_fwi legs`
   - [x] Pass mark, bodies and settings frozen: see "Frozen for the main sweep" below

### What the pilot showed

FWI on CT thigh cvf2060, one noise draw, no outline given:

| Transmits | Fat area, old finder | Fat area, new finder | Muscle area, new | Mislabeled, new |
|---|---|---|---|---|
| 88 | +1.2% | +1.0% | -0.7% | 2.5% |
| 44 | +0.8% | +0.7% | -0.6% | 2.5% |
| 22 | +1.5% | +0.6% | -0.6% | 2.3% |
| 11 | +5.2% | +0.5% | -0.6% | 2.7% |
| 8 | +11.6% | +1.1% | -0.7% | 2.6% |
| 4 | +36.4% | +1.8% | -0.1% | 4.9% |

- **With the new finder, FWI passes at every count, so this thigh has no breaking point yet.**
  The pilot showed that the finder needed fixing, so this is not an independent test.
- **Thin fat breaks sooner.** Largest of the three errors on the practice thighs, which also
  chose the finder, so these are slightly flattering:

  | Fat | 11 transmits | 8 | 4 |
  |---|---|---|---|
  | 6 mm | 7.4% | 6.5% | 14.5% |
  | 14 mm | 3.5% | 2.0% | 7.3% |
  | 24 mm | 1.0% | 0.7% | 8.8% |

- **Stage 2 passes only with stage 3's setting, at 88 (+4.5%) and 44 (+2.0%),** with about 8%
  mislabeled. That setting misses nearly all the fat on the 6 mm practice leg, so it only suits
  thick fat. The largest of stage 2's three errors here, with each tuning:

  | Transmits | Tuned on circles | Tuned on legs | Stage 3's setting |
  |---|---|---|---|
  | 88 | 40.7% | 14.2% | 8.3% |
  | 44 | 14.0% | 13.4% | 7.7% |
  | 22 | 24.1% | 22.9% | 11.8% |
  | 11 | 23.1% | 18.0% | 32.5% |
  | 8 | 26.9% | 21.2% | 35.6% |
  | 4 | 40.6% | 39.9% | 83.2% |

  Report both settings in the sweep, so stage 2 gets its best chance.

### Checking FWI on the made-up legs

The skin finder was frozen first, so these legs did not help choose it. Fat area error, with
the mislabeled share in brackets. Muscle area was within 1.1%, except +3.4% on the 14 mm leg
with 4 transmits.

| Average fat | 11 transmits | 8 | 4 |
|---|---|---|---|
| 6 mm | **+7.2%** (1.4%) | +0.3% (2.8%) | **-9.5%** (7.3%) |
| 14 mm | +2.0% (1.1%) | +3.4% (1.9%) | **+24.4%** (18.6%) |
| 24 mm | +1.1% (0.9%) | +2.2% (1.4%) | **+10.6%** (6.8%) |

- **FWI breaks between 8 and 4 transmits on all three legs.** The CT thigh passed at 4, so one
  body is not enough to find the breaking point.
- **What breaks first is the skin edge.** Given the true outline, every fat area error is
  within 4%, though that hides any mistake outside the skin.
- **6 mm fails at 11 but passes at 8.** At 8 the skin is too far out in some places and too far
  in at others, which cancels: more of the leg is mislabeled than at 11.
- **5% is very strict for thin fat.** 5% of 6 mm is 0.3 mm, half of one 0.6 mm cell.
- The 14 mm run with 4 transmits stalled with J 6% above the noise. We have not tested whether
  more updates would help.

### Frozen for the main sweep

Written down before the first sweep run.

- **Pass mark:** muscle area within 5%, at most 5% mislabeled, and fat area within 5% **or**
  within 0.5 mm of average fat thickness, whichever allows more. That gives 9.6% at 5 mm of fat,
  6.9% at 7 mm, 5.5% at 9 mm, and 5% from 11 mm up. The 0.5 mm was added after the 6 mm practice leg missed
  5% at 11 transmits, so the write-up must also give the results under the plan's plain 5%.
- **Breaking point:** the fewest transmits where every body passes, and where every larger
  number passes too.
- **Bodies (12):** ten made-up legs with 5, 7, 9, 11, 13, 15, 17, 20, 22 and 25 mm of fat, with
  shapes from a fixed random seed, and the other leg of CT slices cvf2020 and cvf2120. Both CT
  legs are from one woman, and the pilot used her opposite leg, so they are not independent people.
- **Transmits:** 44, 22, 11, 8 and 4 on every body, and 88 on `leg05`, `leg20` and `cvf2020`.
  88 sensors cannot be spaced evenly for 5, 6 or 7 transmits.
- **Methods:** FWI from water, and stage 2 with both its tuned setting and stage 3's. Neither is
  given the outline. FWI starting from the travel-time map is left for later.
- **Noise:** one draw for each body, different for every body. Bone counts as muscle.
- **Settings:** `STAGE2_SETTINGS`, `FWI_SKIN` and the stopping rule in `budget.py`.

**The main sweep**

7. [x] Build the bodies, and record each one once with all 88 transmits. Smaller scans reuse
   part of the same recording, so there is nothing to rescan.
8. [x] Run every body, transmit count and method: `python -m usct.sweep`. Save each result as it finishes, so a crash
   or a closed laptop loses only one run.
9. [x] Repeat with other noise draws near the breaking point: `python -m usct.sweep repeat`, on all
   12 bodies with 11, 8 and 4 transmits. `python -m usct.sweep repeats` compares them.

### What the sweep showed

63 runs in 8 hours 40 minutes. `python -m usct.sweep report` prints every score, and
`python -m usct.sweep chart` draws `step4_sweep.png`. No prediction was in `NOTES.md` when it finished.

Bodies where FWI passed, without being given the outline:

| Transmits | Frozen pass mark | Plain 5% | Largest fat area error | What failed the frozen mark |
|---|---|---|---|---|
| 88 (3 bodies) | 3 of 3 | 2 of 3 | 7.6% | |
| 44 | 10 of 12 | 10 of 12 | 10.0% | 5 mm, 7 mm |
| 22 | 11 of 12 | 10 of 12 | 10.5% | 5 mm |
| **11** | **12 of 12** | 11 of 12 | 5.8% | |
| **8** | **12 of 12** | **12 of 12** | 4.8% | |
| 4 | 6 of 12 | 6 of 12 | 13.9% | 5, 7, 9, 15, 25 mm, cvf2120 |

- **By the frozen definition there is no clean breaking point.** It asks that every larger count
  passes too, and the thinnest legs fail at 44 and 22. Changing that definition now would be
  choosing the rule after seeing the answer, so report it as it is.
- **Running out of transmits shows up between 8 and 4.** Failures jump from 0 to 6 of 12.
- **The misses at 44 and 22 are not from too little data.** FWI draws the fat 0.1 to 0.5 mm too
  thick on every body at those counts. That is 10% of a 5 mm layer and 1% of a 20 mm one. The
  misses are small: 10.0% and 10.5% against a limit of 9.6%, and 6.95% against 6.93%.
- **Thin legs doing better at 8 is probably luck.** On the 5 mm leg the mislabeled share rises from
  1.6% to 2.8% while the area error falls to 0.2%, so mistakes cancel.
- **The skin edge breaks first.** Given the true outline, FWI passes on every body at every count,
  with fat area within 4.7%. That hides any mistake outside the skin.
- **Stage 2 never passes** without an outline, on any body at any count, with either setting.
- **Limits:** one noise draw per body, made-up shapes for ten of the twelve, and both CT legs from
  one woman.

### What the repeats showed

Two new noise draws. Everything else was the same. Bodies where FWI passed the frozen mark:

| Transmits | Main sweep | New draw 1 | New draw 2 | Together |
|---|---|---|---|---|
| 11 | 12 of 12 | 12 of 12 | 12 of 12 | 36 of 36 |
| 8 | 12 of 12 | 11 of 12 | 11 of 12 | 34 of 36 |
| 4 | 6 of 12 | 9 of 12 | 7 of 12 | 22 of 36 |

- **11 was enough on every body, in all three draws.** The closest call is the 5 mm leg: +5.8%,
  +9.0% and +6.6% against its 9.6% limit. It would fail a plain 5% mark every time. The 11 runs
  were added after seeing the 9 mm leg fail at 8.
- **"8 is enough on every body" does not hold.** The 9 mm leg failed at 8 in both new draws, with
  +6.0% and +6.9% against its 5.5% limit. That is about 0.6 mm of thickness.
- **The drop between 8 and 4 is real:** 2 failures in 36 runs, against 14.
- **Fat thickness matters most.** The three legs under 10 mm pass 7 of 9 runs at 8 and 1 of 9 at 4.
  The other nine bodies pass 27 of 27 at 8 and 21 of 27 at 4. This split was made after seeing the
  results.
- **The 5 mm leg's 0.2% at 8 was luck.** The new draws gave -4.5% and -1.8%, all with about 3%
  mislabeled. It still passed every time.
- **At 4, noise decides some bodies.** The 5 mm leg, the 9 mm leg and cvf2120 always fail. The 7 mm
  leg, 15 mm leg, 25 mm leg and cvf2020 pass on some draws and fail on others.
- Given the true outline, FWI passed all 108 of these runs. Stage 2 passed none without it.
- 88, 44 and 22 transmits still have only one draw each. The 5 mm leg failed at 44 and 22 and the
  7 mm leg at 44, so by the frozen rule there is still no clean breaking point.

**What else breaks it, one at a time**

10. [x] **Repeatability:** move and turn the body a few millimeters and scan again. How much do
    the numbers change? For someone scanned every month, this may matter most.
    `python -m usct.moved` runs it and `python -m usct.moved report` prints the table.
    Frozen before the first run:
    - **Legs:** 5, 9 and 15 mm of fat, and cvf2120. cvf2020 is too wide to move safely.
    - **Visits:** six per leg, each shifted up to 5 mm in a random direction, turned up to 5
      degrees either way, and given new noise. 11 transmits, FWI only, same settings as the sweep.
    - **Compared with:** the three scans of each leg that did not move, which show the noise alone.
      Three is few, so that comparison is rough.
    - **What it reports:** the standard deviation of the fat and muscle area errors from visit to
      visit, and 2.77 times that. Two visits differ by less than that 95% of the time when
      nothing has changed, so a bigger change is probably real.
    - **It passes** if all 24 visits pass the sweep's pass mark. There is no pass mark for the spread.
### What moving the leg showed

All 24 visits passed. Fat area error, and its standard deviation from visit to visit:

| Leg | Average error, moved | Average, still | Spread, moved | Spread, still | Smallest real change in fat |
|---|---|---|---|---|---|
| 5 mm | +8.0% | +7.2% | 1.26 | 1.67 | 3.5% |
| 9 mm | +3.7% | +3.6% | 0.70 | 0.96 | 1.9% |
| 15 mm | +1.9% | +1.8% | 0.43 | 0.54 | 1.2% |
| cvf2120 | +1.2% | +1.3% | 0.30 | 0.19 | 0.8% |

- **Moving the leg adds no spread we can see beyond the noise.** With three still scans per leg, a
  small effect could be hidden.
- **The smallest real change is about 0.18 mm of average fat on all four legs.** Pooling the legs,
  the range that fits the data is about 0.14 to 0.26 mm. For muscle it is at most 0.5% of the area.
- **FWI is off by a steady amount, and that mostly cancels between visits.** The 5 mm leg reads
  about 8% too fat every time, but its visits agree within 3.2 points.
- The 5 mm leg came close to its 9.6% limit twice, at +9.3%. It would fail a plain 5% every time.
- **Not tested:** legs that really gained or lost fat, a leg that changes shape when it is moved or
  squeezed, tilting or sliding it along its length, and water at another temperature.

11. [x] **Sensor position errors:** 0.1, 0.5 and 1 mm.
    `python -m usct.misplaced` runs it and `python -m usct.misplaced report` prints the table.
    Frozen before the first run:
    - **Legs:** the same four as step 10. 11 transmits, FWI only, same settings as the sweep.
    - **Errors:** every sensor is moved by the same distance, each in its own random direction.
      FWI still assumes a perfect ring, with no calibration.
    - **Compared with:** the main sweep's scan of the same leg, which has the same noise and no
      sensor error. So any difference comes from the sensors.
    - **An error size passes** if all four legs pass the sweep's pass mark.
    - **Limit:** one set of random directions per leg.
    - **Changed during the run:** the third 1 mm scan crashed, because FWI reached speeds above
      1,837 m/s, which the simulator cannot follow. FWI now halves its step when that happens, as it
      does when J rises. No earlier run reached that limit, so no earlier result changes.
### What misplacing the sensors showed

Fat area error, with the mislabeled share in brackets. **0.1 mm passes on all four legs. 0.5 mm
and 1 mm fail on all four.** We did not test in between.

| Leg | Perfect | 0.1 mm off | 0.5 mm off | 1 mm off |
|---|---|---|---|---|
| 5 mm | +5.8% (1.5%) | +6.1% (1.4%) | **+427%** (66%) | **+509%** (103%) |
| 9 mm | +2.6% (0.9%) | +2.8% (1.0%) | **+136%** (34%) | **+252%** (72%) |
| 15 mm | +1.8% (0.9%) | +2.0% (1.1%) | **+122%** (48%) | **+165%** (76%) |
| cvf2120 | +1.4% (2.7%) | +2.4% (3.6%) | **+107%** (60%) | **+163%** (106%) |

- **The skin edge breaks, not the leg.** FWI explains the wrong timing mostly with false specks in
  the water near the sensors. The skin finder takes those for skin, so water counts as fat.
- **Given the true outline, every scan passes,** even at 1 mm: fat within 4.9%, muscle within
  1.8%. That hides the specks outside the leg, so it does not count as a pass. The inside of the
  leg does get blotchier: on two legs we checked, the average speed error grew from 8-10 to 15 m/s.
- **J gives a warning without knowing the truth.** It ended 1.3 times the noise at 0.5 mm and about
  2.1 times at 1 mm, but at most 1.03 at 0.1 mm.
- **Not tested:** finding the real positions from a water scan first, which real scanners can do.
  Any new skin finder must be tuned on the practice legs, not on these four.

**Added after step 11: water calibration.** Can a scan of plain water find the misplaced
sensors? `python -m usct.calibrated` runs it, and `python -m usct.calibrated report` prints the
table. Frozen before the first run:

- **Scans:** the eight that failed in step 11, at 0.5 and 1 mm. Same legs, sensors and noise.
- **Calibration:** one water scan with the same 11 transmits and its own 5% noise. Arrival times
  against a simulated perfect ring give the positions, by least squares. FWI uses those.
- **An error size passes** if all four legs pass the sweep's pass mark. The skin finder and every
  other setting stay the same.
- **Assumed:** the water's sound speed is known exactly, and all sensors are otherwise identical.
- **Checked first** on leg20's sensor layout, which does not count: 1 mm off was found to within
  0.08 mm.

### What calibrating with water showed

**Both error sizes pass on all four legs.** Fat area error, with the mislabeled share in brackets:

| Leg | Perfect sensors | 0.5 mm off, calibrated | 1 mm off, calibrated | 1 mm off, not calibrated |
|---|---|---|---|---|
| 5 mm | +5.8% (1.5%) | -0.4% (1.4%) | +2.0% (1.6%) | **+509%** (103%) |
| 9 mm | +2.6% (0.9%) | +2.8% (1.1%) | +1.5% (0.9%) | **+252%** (72%) |
| 15 mm | +1.8% (0.9%) | +1.4% (0.9%) | +1.4% (0.9%) | **+165%** (76%) |
| cvf2120 | +1.4% (2.7%) | +0.5% (2.7%) | +0.4% (2.7%) | **+163%** (106%) |

- Every position was found to within about 0.08 mm, whether the sensors started 0.5 or 1 mm off.
- On leg20's layout, nearly all of that was the whole ring coming out 0.07% too small. Without it,
  the error was 0.015 mm. More water scans do not reduce it, so it is not noise. The likely cause
  is that the "real" scans and FWI use different grids, where waves travel at slightly different speeds.
- **Seven of the eight have less fat error than with perfect sensors, and all eight less muscle
  error.** Calibration may also cancel that grid mismatch, which would explain part of FWI's steady
  "fat too thick" error. That is a guess. To test it, calibrate the perfect sensors too.
- **Limits:** one set of directions per leg, water speed known exactly, and sensors that differ only
  in position.

**Testing that guess:** `python -m usct.calibrated perfect` calibrates perfect sensors on the same
four legs. Written before running: if the guess is right, the fat error shrinks on all four legs.

It did shrink on all four, so the guess holds up:

| Leg | Fat error, not calibrated | Calibrated | Muscle error, not calibrated | Calibrated |
|---|---|---|---|---|
| 5 mm | +5.8% | -2.7% | -0.6% | -0.4% |
| 9 mm | +2.6% | +1.6% | -0.5% | -0.3% |
| 15 mm | +1.8% | +0.4% | -0.7% | -0.3% |
| cvf2120 | +1.4% | +0.7% | -0.9% | -0.4% |

- **At least part of "FWI draws fat too thick" comes from our two grids, not from FWI.** The main
  sweep, the repeats and step 10 were not calibrated, so they include it.
- The 5 mm leg went from too thick to too thin, and its mislabeled share rose from 1.5% to 2.0%, so
  thin fat is still the least certain.
- This may be why 44 and 22 transmits failed on the thinnest legs. We did not rerun those.

12. [ ] **Frequency:** lower and higher pulses. Not done. Left for later, see the end.
13. [x] **Bone:** put it back and see what happens.
    `python -m usct.tissue` runs it, with varied tissue speeds as a second test, and
    `python -m usct.tissue report` prints the table.

    **Tried first on the pilot leg, cvf2060, which does not count.** Without bone it had +0.5% fat
    area error and 2.7% mislabeled. With bone:

    | FWI | Fat area | Mislabeled | Final J | Fastest speed it drew |
    |---|---|---|---|---|
    | Usual time steps | **+18.2%** | **14.9%** | 1.70 times the noise | 1,837 m/s, the most it can simulate |
    | Steps half as long | **+19.3%** | **15.2%** | 1.69 times the noise | 2,040 m/s, though bone is 3,183 |

    Shorter steps remove the speed limit but do not fix it, so the limit was not the main problem.
    Nothing else was tried. Frozen after that, before the main run:
    - **Bone, 5 legs:** the four from step 10 and cvf2020. CT legs get their real femur, made-up legs
      a round one 28 mm across with 13 mm of marrow. FWI uses the shorter steps.
    - **Varied tissue, 4 legs, no bone:** each leg draws its average fat speed from 1440 to 1470 m/s
      and muscle from 1555 to 1600, plus random patches of 10 and 15 m/s. Usual FWI.
    - **Both:** 11 transmits, the sweep's noise and skin finder, perfect sensors, no calibration.
    - **Scoring:** the sweep's pass mark, against the leg without bone, so bone and marrow count as
      muscle. **Each test passes** if all its legs pass.
    - **Expected:** bone fails, going by the pilot leg.

### What bone and varied tissue showed

**Both tests fail.** Bone fails on all five legs, and varied tissue on three of four. Fat area
error, with the mislabeled share in brackets:

| Leg | Uniform, no bone (main sweep) | With bone | Varied tissue |
|---|---|---|---|
| 5 mm | +5.8% (1.5%) | **+31.0%** (6.8%) | **-22.6%** (3.9%) |
| 9 mm | +2.6% (0.9%) | **+14.1%** (4.2%) | **-15.7%** (3.9%) |
| 15 mm | +1.8% (0.9%) | **+14.7%** (6.4%) | **-14.7%** (5.9%) |
| cvf2120 | +1.4% (2.7%) | **+12.4%** (10.5%) | +1.2% (3.3%) |
| cvf2020 | +0.6% (2.2%) | **+10.1%** (8.2%) | not run |

Muscle area stayed within 2.6% in all nine scans. Given the true outline, all nine would pass, with
fat within 4.8%. That hides mistakes outside the skin, so it does not count as a pass.

**Bone**
- FWI never matches the recordings: J ends 1.35 to 1.84 times the noise. It draws nothing faster
  than 1,973 m/s, though bone is 3,183.
- The likely reason is cycle skipping. Sound through bone arrives so early that FWI lines up the
  wrong peaks of the wave. We did not check this directly.
- FWI puts streaks across the leg and false specks in the water, and the skin finder takes some for skin.
  **Later we found that this causes most of the fat error.** See "What the new finder showed".

**Varied tissue**
- **FWI itself did well.** J reaches the noise on all four legs. The skin finder is what failed.
- The finder calls something skin when it is 25 m/s slower than water, so below 1,475 m/s. That is
  halfway to fat at exactly 1,450. The three legs that failed have fat averaging 1,465 to 1,469
  m/s, so slices of real fat at the skin were called water. The one that passed averages 1,445.
- **So the finder was quietly using the true fat speed.** The main sweep's legs all have fat at
  1,450, so its passes depend on that. This is the most important limit on the main result.
- **J does not warn about this one.** It looked fine at 1.00 to 1.01 times the noise.

**Checked afterwards, on saved maps only.** These do not change the result:
- **No fixed cutoff we tried works for all.** 15 m/s passes the three failed varied legs, but fails
  every leg of the main sweep.
- **Halfway to the fat speed FWI drew on each leg** passes three of the four varied legs. The 5 mm
  leg just misses, at +10.0% against 9.6%. But it also fails two of the twelve main sweep legs that
  passed, 5 mm and 25 mm, so it is not a fix yet. A better finder must be tuned on the practice
  legs and tested on new ones.

**Limits:** one draw of speeds and one of noise per leg, made-up patterns, and round femurs in
the made-up legs. No sound absorption.

## A better skin finder

Added on December 31, 2026, after step 13. The old finder looks for a fixed speed, 1,475 m/s, so it
only suits fat near 1,450. The new one, `find_edge()` in `src/usct/edge.py`, looks for the edge itself:

1. In 360 directions, score each distance by how much the speed drops there, going inward.
2. Pick the smooth closed loop with the best total, so a speck in the water cannot win.
3. Read off the fat speed just inside the loop, and put the skin halfway from water to that.

**Tuned on practice legs only:** `python -m usct.varied_practice` made six new practice scans with
varied tissue, and `python -m usct.tune_edge` scores the options on those and the 18 older maps.
Largest of the three errors, on average:

| Finder | 18 maps, uniform | 6 maps, varied tissue |
|---|---|---|
| Old | 6.4% | 17.6% |
| New | 5.2% | 5.5% |
| Given the true outline | 2.2% | 5.1% |

The top choice made the loop twice as stiff and did slightly better, 4.8% on uniform tissue. We took
the milder one because even stiffer settings can fail badly, by over 200%.

**Frozen before the test,** `python -m usct.new_legs`:
- **Legs (8), none used before:** made-up legs with 5, 7, 9, 12, 16 and 22 mm of fat, and CT slices
  cvf2040 and cvf2100. The CT slices are from the same woman, 2 cm from ones we have used.
- **Tissue:** all varied, as in step 13. Average fat speeds are spread evenly from 1440 to 1470 m/s and
  muscle from 1555 to 1600, in a random order.
- **Everything else:** 11 transmits, 5% noise, usual FWI, no outline, no bone, the sweep's pass mark.
- **It passes** if all eight legs pass. The old finder is scored on the same maps.
- **Then** `python -m usct.new_legs old` scores both finders on the maps saved earlier in stage 4. Those
  legs were seen before, so that only checks whether anything got worse.
- **Known risk:** fat and muscle are still split at a fixed 1,515 m/s, which also assumes their speeds.
  On the 6 mm practice leg with slow fat, even the true outline gave +11.4% fat. Splitting halfway
  between each leg's own speeds helped thick fat and hurt thin fat, so it was left out.
- **Seen before freezing:** on the pilot leg with bone, the new finder gives +2.3% fat instead of
  +19.3%, but 5.1% mislabeled, just over the limit.

### What the new finder showed

**The test fails by its frozen rule: 6 of 8 new legs pass, and it needed all eight.** The old finder
passes 4 of the 8. Fat area error, with the mislabeled share in brackets:

| Leg | Average fat speed | Limit | Old finder | New finder | Given the true outline |
|---|---|---|---|---|---|
| 5 mm | 1440 | 9.5% | **+22.6%** (3.5%) | **+18.9%** (3.2%) | **+13.0%** (1.9%) |
| 7 mm | 1470 | 6.9% | **-59.5%** (13.9%) | **+19.1%** (4.2%) | +6.3% (1.7%) |
| 9 mm | 1449 | 5.5% | +1.4% (1.9%) | -0.1% (1.9%) | +2.0% (1.0%) |
| 12 mm | 1461 | 5% | **-8.5%** (3.2%) | -4.9% (2.2%) | -2.4% (1.0%) |
| 16 mm | 1453 | 5% | -0.9% (2.0%) | +0.0% (1.5%) | -0.0% (0.7%) |
| 22 mm | 1457 | 5% | -0.3% (2.0%) | +1.3% (1.4%) | +1.6% (1.0%) |
| cvf2040 | 1444 | 5% | +2.0% (3.4%) | +0.9% (3.0%) | +1.1% (2.2%) |
| cvf2100 | 1466 | 5% | **-5.4%** (5.1%) | +1.7% (3.3%) | +0.5% (2.2%) |

- **All six legs with 9 mm of fat or more pass, whatever their fat speed.** The two thinner legs fail.
  That split was made after seeing the results.
- **The 5 mm leg would fail even with a perfect skin line,** because fat and muscle are split at a fixed
  1,515 m/s. This is the risk written down before the test.
- **On the 7 mm leg the skin itself is too far out.** The likely reason, not checked, is blur: a thin layer
  looks faster than it is, so halfway to it is too close to water.

**On the older stage 4 maps,** which had been seen before:

| Maps | Old finder | New finder |
|---|---|---|
| Uniform, 11 transmits | 36 of 36 | 35 of 36 |
| Uniform, 8 transmits | 34 of 36 | 29 of 36 |
| Uniform, 4 transmits | 22 of 36 | 27 of 36 |
| Leg moved and turned | 24 of 24 | 23 of 24 |
| Sensors 0.1 mm off | 4 of 4 | 3 of 4 |
| Sensors 0.5 mm off, not calibrated | 0 of 4 | 3 of 4 |
| Sensors 1 mm off, not calibrated | 0 of 4 | 0 of 4 |
| With bone | 0 of 5 | 4 of 5 |
| With varied tissue | 1 of 4 | 4 of 4 |

- **It loses ground on thin fat.** Every scan that passed before and fails now has 5 or 7 mm of fat. The
  old finder had the right fat speed built in there, which a real scanner would not.
- **Most of the bone failure was the skin finder,** not FWI's picture of the leg. The bone itself is still
  drawn wrong. The leg that still fails, cvf2020, is at the 5% mislabeled limit. This needs a
  test on new legs before anyone relies on it.
- The frozen stage 4 results keep the old finder. Use the new one from here on, for fat of 9 mm or more.

**Next, if we go on:** thin fat, by allowing for the blur when reading fat's speed and when splitting fat
from muscle. That needs tuning on practice legs and another set of new legs.

## Stage 4 in short

These are the frozen results, with the old skin finder. "What the new finder showed" above has the update.

> **In simulated legs with uniform tissue and no bone, 11 transmits kept fat and muscle area
> within our pass mark on all 12 bodies, in all three noise draws. By 4, the skin edge breaks.
> With bone, or with fat whose speed we did not know in advance, 11 transmits was not enough.**

| Test, 11 transmits | Result |
|---|---|
| 12 bodies, 3 noise draws | 36 of 36 pass |
| 8 transmits instead | 34 of 36 pass |
| 4 transmits instead | 22 of 36 pass |
| Leg moved and turned | 24 of 24 pass. Smallest real change about 0.18 mm of fat |
| Sensors 0.1 mm off | 4 of 4 pass |
| Sensors 0.5 or 1 mm off | 0 of 8 pass, or 8 of 8 after a water scan |
| With bone | **0 of 5 pass** |
| With varied tissue speeds | **1 of 4 pass** |

- **What breaks first is always the skin edge.** It fails with too few transmits, misplaced sensors, bone
  and varied tissue. Given the true outline, nearly everything passes. So the next thing to improve
  is finding the skin. We did that next: see "A better skin finder".
- **There is no clean breaking point by the frozen rule,** because the thinnest legs also failed at 44
  and 22. Part of that may be our two grids not matching, which calibration reduces. Not rerun.
- **We did not try bone or varied tissue with more than 11 transmits.** So we cannot say if they need
  more data or a better method.

## What it will cost

On this Mac, the CT thigh took about 20 minutes with 88 transmits and 12 updates, and the
time should shrink along with the number of transmits. The new stopping rule allows up to 30
updates, so these estimates allow for more than 12:

| Run | Time |
|---|---|
| Pilot: one body, one method, six transmit counts | took 70 minutes |
| Sweep: 12 bodies, one FWI start, 88 transmits on only 3 | about 10 hours, so overnight |
| The same with both FWI starts | about 20 hours |
| Each extra noise draw | the same again |

Travel time alone adds almost nothing. The plan suggests a RunPod GPU for sweeps, but that
means rewriting the simulator to run on one. Do the pilot first, then decide.

## Tests

1. **Same answer:** using all 88 transmits matches stage 3 exactly.
2. **Right transmits:** a scan with 22 transmits uses every 4th one, and listens on all 88.
3. **No peeking:** the code that chooses settings never receives the true map.
4. **Known areas:** the area scores are right on a disk you can work out by hand.
5. **Restart:** stopping and restarting the sweep gives the same table.

## What the result looks like

One chart: transmits across the bottom, worst fat area error up the side, one line per
method, and a horizontal line at the pass mark. Where a line crosses it is the answer.

These would all be good results:

- **It breaks at a clear number.** That is the finding.
- **It barely breaks at all.** "You need far less than you think" is a strong result.
- **It depends on the body.** Then what decides it, fat thickness or size?

## Done when

- [x] The literature check is written up, with what is new here
- [ ] Your predicted breaking point was written down before the pilot. **It was not,** and it
      cannot be added now. Say so if asked.
- [x] The pass mark, bodies and settings were frozen before the main sweep
- [x] At least 10 bodies, with the worst case reported and where the bodies came from
- [x] The finding holds with different noise draws. It does at 11 transmits. "8 is enough" did not
- [x] You can say what breaks first, and why
- [x] One command rebuilds the main chart: `python -m usct.sweep chart`
- [x] `NOTES.md` has the results and the limits. There are no stage 4 predictions to add

## Say this with any result

It is 2D and simulated. In the main result all fat has one speed, all muscle has another, and
there is no bone. **We tested bone and varied speeds, and the method fails with them.** Sound absorption is left
out. Ten of the twelve legs are made up, and the other two are from one woman. It is based on public
information about their scanner.

## Leave for later

Other pulse frequencies (step 12), measuring thin fat without knowing its speed, and a better starting
map for legs with bone.

The slider demo and the email (stage 5), real breast scans (stage 6), the 70 cm torso
(stage 7), 3D and neural networks.
