from collections import defaultdict

import numpy as np


def match(score_notes, played):
    by_pitch = defaultdict(list)
    for n in sorted(played, key=lambda n: n.start):
        by_pitch[n.pitch].append(n)
    return [(s, by_pitch[s[2]].pop(0)) for s in score_notes]


def onset_curve(pairs, seconds_per_tick):
    at = defaultdict(list)
    for (beat, _, _), n in pairs:
        at[beat].append(n.start * seconds_per_tick)
    beats = np.array(sorted(at))
    return beats, np.array([np.median(at[b]) for b in beats])
