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

- [ ] **Pass mark.** The plan says fat area and muscle area both within 5%. Suggested
      addition: at most 5% mislabeled, so canceling mistakes cannot pass. (FWI scored
      2.9% on the CT thigh with every transmit.)
- [ ] **Breaking point.** Suggested: the fewest transmits where **every** body passes, and
      where every larger number passes too. Report the worst body, not only the average.
- [ ] **When FWI stops.** 12 updates was chosen with all transmits. Fewer transmits may
      need more or fewer. Use a rule that does not need the true answer, such as stopping
      when J reaches the noise level or stops falling. Then use it for every run.
- [ ] **Bodies.** At least 10. See the warning below.
- [ ] **Methods.** The plan compares travel time alone, FWI from water, and FWI starting
      from the travel-time map.
- [ ] **Bone.** Keep it as muscle for the main sweep, or include it? Suggested: muscle for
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
   contrast for each number of transmits, on three round practice thighs (6, 14 and 24 mm
   of fat). The choices are frozen in `STAGE2_SETTINGS`. **Even tuned, and with every
   transmit, its worst error averages 38% without an outline,** because it draws the fat
   ring outside the real skin. So also report it given the true outline (34%), and say so.
   Round thighs are hard for stage 2: it was within 5% on the CT thigh in stage 3

**Pilot, on one CT thigh**

5. Run 88, 44, 22, 11, 8 and 4 transmits. Compare with your prediction from derivation 1.
6. Fix anything the pilot shows is wrong. **Then write down the pass mark, the bodies and
   the settings, and freeze them.**

**The main sweep**

7. Build the bodies, and record each one once with all 88 transmits. Smaller scans reuse
   part of the same recording, so there is nothing to rescan.
8. Run every body, transmit count and method. Save each result as it finishes, so a crash
   or a closed laptop loses only one run.
9. Repeat with other noise draws near the breaking point.

**What else breaks it, one at a time**

10. **Repeatability:** move and turn the body a few millimeters and scan again. How much do
    the numbers change? For someone scanned every month, this may matter most.
11. **Sensor position errors:** 0.1, 0.5 and 1 mm.
12. **Frequency:** lower and higher pulses.
13. **Bone:** put it back and see what happens.

## What it will cost

On this Mac, the CT thigh took about 20 minutes with 88 transmits and 12 updates, and the
time should shrink along with the number of transmits. The new stopping rule allows up to 30
updates, so these estimates allow for more than 12:

| Run | Time |
|---|---|
| Pilot: one body, one method, six transmit counts | 60 to 90 minutes |
| Sweep: 10 bodies, one FWI start | 10 to 15 hours, so overnight |
| The same with both FWI starts | 20 to 30 hours |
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

- [ ] The literature check is written up, with what is new here
- [ ] Your predicted breaking point was written down before the pilot
- [ ] The pass mark, bodies and settings were frozen before the main sweep
- [ ] At least 10 bodies, with the worst case reported and where the bodies came from
- [ ] The finding holds with different noise draws
- [ ] You can say what breaks first, and why
- [ ] One command rebuilds the main chart
- [ ] `NOTES.md` has the predictions, the results and the limits

## Say this with any result

It is 2D and simulated. All fat has one speed and all muscle has another. Bone and sound
absorption are left out unless a run says otherwise. It is based on public information about
their scanner.

## Leave for later

The slider demo and the email (stage 5), real breast scans (stage 6), the 70 cm torso
(stage 7), 3D and neural networks.
