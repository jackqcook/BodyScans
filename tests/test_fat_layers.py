from usct.fat_layers import fwi_passes


def test_fwi_must_beat_the_better_stage_2():
    # Each score is (% mislabeled, fat %, speed error). The true fat is 30%.
    stage2s = [(4.0, 33.0, 28.0), (1.2, 30.2, 28.0)]
    assert fwi_passes((0.6, 30.5, 6.0), stage2s, 30.0)
    assert not fwi_passes((0.7, 30.5, 6.0), stage2s, 30.0)  # over half of 1.2
    assert not fwi_passes((0.5, 28.9, 6.0), stage2s, 30.0)  # fat is off by 1.1
