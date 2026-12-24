import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np

from .align import match, onset_curve

ROOT = Path(__file__).resolve().parent.parent


def pianist_transformer(score, seed, temperature=1.0, top_p=0.95):
    sys.path.insert(0, str(ROOT / "vendor" / "pianist_transformer"))
    import torch
    from src.model.generate import batch_performance_render
    from src.model.pianoformer import PianoT5Gemma

    torch.manual_seed(seed)
    model = PianoT5Gemma.from_pretrained(str(ROOT / "models" / "pianist"), torch_dtype=torch.float32)
    return batch_performance_render(model, [score], temperature=temperature, top_p=top_p, device="cpu")[0][0]


def fit_tempo(score_notes, performed, tempo, hold=False):
    inst = performed.instruments[0]
    pairs = match(score_notes, inst.notes)
    beats, onsets = onset_curve(pairs, 0.001)
    k = (beats[-1] - beats[0]) * 60 / tempo / (onsets[-1] - onsets[0])
    t0 = min(n.start for n in inst.notes) * 0.001
    at = lambda tick: max(0.0, (tick * 0.001 - t0) * k + 0.3)
    ends = {id(n): n.end for n in inst.notes}
    if hold:
        for (start, length, _), n in pairs:
            ends[id(n)] = max(n.end, float(np.interp(start + length, beats, onsets)) * 1000)
        for a, b in zip(ordered := sorted(inst.notes, key=lambda n: (n.pitch, n.start)), ordered[1:]):
            if a.pitch == b.pitch:
                ends[id(a)] = max(a.end, min(ends[id(a)], b.start - 20))
    notes = sorted((at(n.start), at(ends[id(n)]), n.pitch, n.velocity) for n in inst.notes)
    return notes, [(at(c.time), c.value) for c in inst.control_changes if c.number == 64]


def clear_pedal(notes, pedals, limit=3, gap=0.12):
    out, down, since = [], False, 0.0
    changes = sorted(pedals)
    onsets = sorted({n[0] for n in notes})
    i = 0
    for t in onsets + [float("inf")]:
        while i < len(changes) and changes[i][0] <= t:
            at, value = changes[i]
            if value >= 64 and not down:
                since = at
            down = value >= 64
            out.append((at, value))
            i += 1
        if not down or t == float("inf"):
            continue
        ringing = sorted({n[2] for n in notes if n[1] > since and n[0] < t})
        blurred = sum(b - a in (1, 2) for a, b in zip(ringing, ringing[1:]))
        following = changes[i][0] if i < len(changes) else float("inf")
        if blurred >= limit and following - t > gap * 2:
            out += [(t, 0), (t + gap, 127)]
            since = t + gap
    return sorted(out)


def soften(velocity, knee=62, ratio=0.5):
    return round(velocity if velocity <= knee else knee + (velocity - knee) * ratio)


def top_notes(score_notes):
    top = {}
    for s, _, p in score_notes:
        top[s] = max(top.get(s, 0), p)
    return top


def follow_dynamics(score_notes, performed, dynamics, width=4.0, keep=0.8):
    top = top_notes(score_notes)
    pairs = match(score_notes, performed.instruments[0].notes)
    beats, onsets = onset_curve(pairs, 0.001)
    lead = np.array([(s, n.velocity) for (s, _, p), n in pairs if p == top[s] and p >= 62], float)
    for n in performed.instruments[0].notes:
        beat = float(np.interp(n.start * 0.001, onsets, beats))
        near = np.exp(-(((lead[:, 0] - beat) / width) ** 2))
        usual = float((near * lead[:, 1]).sum() / near.sum())
        n.velocity = int(np.clip(round(np.interp(beat, *zip(*dynamics)) + (n.velocity - usual) * keep), 18, 100))


def expressive(score_notes, tempo, performed, dynamics=()):
    if dynamics:
        follow_dynamics(score_notes, performed, dynamics)
    notes, pedals = fit_tempo(score_notes, performed, tempo, hold=True)
    notes = [(start, end, pitch, soften(velocity)) for start, end, pitch, velocity in notes]
    return notes, clear_pedal(notes, pedals)


def clock(score_notes, notes):
    beats, seconds = onset_curve(match(score_notes, [SimpleNamespace(pitch=p, start=s) for s, _, p, _ in notes]), 1)
    pace = (seconds[-1] - np.interp(beats[-1] - 8, beats, seconds)) / 8
    return np.r_[beats, beats[-1] + 8], np.r_[seconds, seconds[-1] + 8 * pace]


def steady(score_notes, tempo, seed=1, dynamics=(), turns=(), sway=0.1):
    length = max(s + d for s, d, _ in score_notes)
    bars = int(length / 4)
    in_bar = [[(s, p) for s, _, p in score_notes if b * 4 <= s < b * 4 + 4] for b in range(bars)]
    weight = np.array([len(x) + 0.5 * max([p - 60 for _, p in x], default=0) for x in in_bar], float)
    weight = np.convolve(np.pad(weight, 1, "edge"), [0.25, 0.5, 0.25], "valid")
    weight = (weight - weight.min()) / max(np.ptp(weight), 1e-9)

    grid = np.arange(0, length + 0.01, 0.25)
    slow = 1 + sway * np.exp(-(((grid % 16 - 16) / 1.2) ** 2)) + 0.35 * np.clip((grid - (length - 8)) / 8, 0, 1) ** 2
    seconds = np.r_[0, np.cumsum(slow[:-1] * 0.25 * 60 / tempo)]
    seconds *= length * 60 / tempo / seconds[-1]
    at = lambda beat: float(np.interp(beat, grid, seconds)) + 0.3

    top = top_notes(score_notes)
    rng = np.random.default_rng(seed)
    notes = []
    for s, d, p in score_notes:
        lead = p == top[s] and p >= 62
        velocity = (56 if lead else 40) + 24 * np.interp(s / 4, np.arange(bars) + 0.5, weight)
        if dynamics:
            velocity = np.interp(s, *zip(*dynamics)) * (1 if lead else 0.74)
        velocity += (2 if s % 4 == 0 else 0) - (6 if d < 0.5 else 0) + rng.normal(0, 1.5)
        start = at(s) + (0 if lead else 0.012) + rng.normal(0, 0.004)
        notes.append((max(0, start), at(s + d), p, int(np.clip(velocity, 20, 95))))
    notes.sort()
    turns = turns or [b * 4 for b in range(bars)]
    pedals = [x for beat in turns for x in ((at(beat) + 0.02, 0), (at(beat) + 0.14, 127))]
    return notes, clear_pedal(notes, pedals)
