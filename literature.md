# Literature check for stage 4

Searched on December 30, 2026. The question: **has anyone already measured how few transmits
FWI needs to get fat and muscle area right in a leg?**

**Short answer: I found every piece of it, but not the whole.** Ultrasound tomography of
thighs, fat thickness from ultrasound tomography, and reconstruction from few transmits have
all been done. I did not find anyone who varied the number of transmits and scored fat and
muscle area. That was about a dozen web searches, so say "we did not find", not "nobody has".

## The closest work

"Read" means the parts of the full text that matter here, not every page.

| Paper | What they did | How it differs from this project | Checked |
|---|---|---|---|
| [Garrett et al., Caltech](https://arxiv.org/pdf/2307.00110), 2023 preprint; in Nature Biomedical Engineering, 2026 | Whole slices of real abdomens and legs, 512 receivers and one transmitter that circles the body. Fat thickness checked against a lard phantom and calipers | Fat thickness comes from the reflection image, on the abdomen. 1,800 pulses in 10 seconds, and no test of fewer | Read the preprint |
| [Sun et al.](https://arxiv.org/pdf/2605.25139), 2026 preprint | FWI on legs with bone: simulated, phantom, and one real thigh | About making FWI work with bone. All 512 elements fire, using 2,048 transmit events. I found no fat or muscle areas | Read |
| [Generative neural physics](https://arxiv.org/pdf/2508.12226), 2025 preprint | 3D maps of real arms and legs, using a trained network | A faster method, not a test of how little data is enough | Skimmed |
| [APS-USCT](https://arxiv.org/pdf/2407.14564), 2024 | Shows breast images getting worse with fewer sources and receivers, then fills the gap with a network | Breast, not legs. Scores how similar the images look, not tissue area | Read in part |
| [UCT-GAN](https://pubmed.ncbi.nlm.nih.gov/39426346/), 2025 | Reflection images from 8 transmissions that look comparable to 512 | Reflection images from a trained network, not sound speed from FWI | Search result only |
| [QT Imaging, whole body](https://www.academicradiology.org/article/S1076-6332(23)00033-8/fulltext), 2023 | Tissue speeds and volumes in piglets, compared with MRI | Animals, and no test of fewer transmits that I saw | Search result only |
| [Source encoding, "WISE"](https://arxiv.org/pdf/1501.00021), 2015 | Combines many sources to make FWI's computing cheaper | Saves computing, not scan time | Search result only |
| [Spatial response identification](https://arxiv.org/abs/2103.10722), 2021 | Works out where each real sensor is and how it behaves, before FWI | A fix for step 11's problem. No test of how much error is too much, that I saw | Search result only |

## What this means for us

- **"FWI works with few transmits" is not new.** Images from very few transmissions exist.
- **What may be new is the score:** how few transmits keep fat and muscle *area* within a set
  limit, which body breaks first, and how small a change between visits can be trusted.
- **Bone is the biggest warning.** Sun et al. report that ordinary FWI starting from water, which
  is what we do, struggles with bone at 0.25 MHz and up. Lower frequencies should help, and ours is
  100 kHz, but step 13 still failed with bone on every leg.
- **Our frequency is low.** Their thigh data covers 0.25 to 1.2 MHz. Ask whether a real device can
  send 100 kHz well, because our result may depend on it (step 12).
- **Real scanners calibrate.** If step 11 fails, the next question is how well a water scan can
  find the sensors.
- **Transmits may not be what limits scan time.** Garrett et al. say theirs is limited by how fast
  the transmitter turns and how fast data can be recorded.

## Still to do

- Read Sun et al. and Garrett et al. in full. They matter most.
- Read the 2023 QT Imaging paper and UCT-GAN, which I only saw in search results.
- Look through the papers that cite them, for fewer transmits and for body composition.
