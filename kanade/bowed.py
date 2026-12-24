from collections import Counter
from pathlib import Path

import numpy as np
from scipy.ndimage import uniform_filter1d
from scipy.signal import butter, sosfilt

from .sound import SR, sfizz

VSCO = Path(__file__).resolve().parent.parent / "sounds/vsco2"
# パート名: 録音、左右の位置（-1 が左、1 が右）、音量 dB
SEATS = {
    "violin": ("ViolinEnsSusVib.sfz", -0.45, 0.0),
    "violin2": ("ViolinEnsSusVib.sfz", -0.15, -4.0),
    "viola": ("ViolaEnsSusVib.sfz", 0.2, -2.0),
    "viola2": ("ViolaEnsSusVib.sfz", 0.2, -2.0),
    "cello": ("CelloEnsSusVib.sfz", 0.45, 0.0),
    "cello2": ("CelloEnsSusVib.sfz", 0.45, 0.0),
    "contrabass": ("ContrabassSusVB.sfz", 0.3, -5.0),
    "violin_short": ("ViolinEnsSpic.sfz", -0.45, 4.0),
    "viola_short": ("ViolaEnsSpic.sfz", 0.2, 2.0),
    "cello_short": ("CelloEnsSpic.sfz", 0.45, 4.0),
}
SOFT, LOUD, SLOT, SHORT_SLOT = 40, 100, 12.0, 2.5
JOIN, REBOW, RELEASE = (int(s * SR) for s in (0.14, 0.5, 0.6))
DISTANCE = 3000


def envelope(x, seconds):
    return np.sqrt(np.maximum(uniform_filter1d((x**2).mean(0), int(seconds * SR)), 1e-12))


def recordings(sfz, pitches):
    slots = [(i * SLOT, p, v) for i, (p, v) in enumerate((p, v) for p in pitches for v in (SOFT, LOUD))]
    audio = sfizz([(t, t + SLOT - 1, p, v) for t, p, v in slots], [], tail=1, sfz=sfz)
    takes = {}
    for t, p, v in slots:
        x = audio[:, int(t * SR) : int((t + SLOT - 1) * SR)].astype(np.float64)
        x /= np.sqrt((x**2).mean(1, keepdims=True))
        body = np.median(envelope(x, 0.05)[int(1.2 * SR) : int(4 * SR)])
        x *= np.clip(body / envelope(x, 0.4), 0.25, 4) ** 0.8 / body
        sounding = np.flatnonzero(envelope(x, 0.05) > 0.5)
        takes[p, v] = x, int(sounding[0]), int(sounding[-1] - 0.2 * SR)
    return takes


def stroke(take, joined, need, rng):
    x, ready, end = take
    inside = lambda: ready + int(rng.uniform(0.4, 1.2) * SR)
    first = inside() if joined else max(0, ready - int(0.1 * SR))
    out = x[:, first : min(first + need, end)]
    ramp = np.linspace(0, np.pi / 2, REBOW)
    while out.shape[1] < need:
        more = x[:, (again := inside()) : min(end, again + need - out.shape[1] + REBOW)]
        blend = out[:, -REBOW:] * np.cos(ramp) + more[:, :REBOW] * np.sin(ramp)
        out = np.concatenate([out[:, :-REBOW], blend, more[:, REBOW:]], axis=1)
    return out / np.sqrt((out**2).mean()), 0 if joined else ready - first


def swell(length, n, joined, held):
    along, seconds = np.linspace(0, 1, n), np.arange(n) / SR
    db, depth = 2 * min(1, length / 2) * np.sin(np.pi * along), 5 + 1.25 * min(length, 8)
    if length >= 2 and not joined:
        db -= depth * np.clip(1 - seconds / min(1.2, 0.4 * n / SR), 0, 1) ** 2
    if length >= 2 and not held:
        db -= depth * np.clip((along - 0.4) / 0.6, 0, 1) ** 1.5
    return 10 ** (db / 20)


def hits(sfz, pitches):
    slots = [(i * SHORT_SLOT, p, v) for i, (p, v) in enumerate((p, v) for p in pitches for v in (SOFT, LOUD) for _ in range(2))]
    audio = sfizz([(t, t + SHORT_SLOT - 0.5, p, v) for t, p, v in slots], [], tail=1, sfz=sfz)
    takes = {}
    for t, p, v in slots:
        x = audio[:, int(t * SR) : int((t + SHORT_SLOT) * SR)].astype(np.float64)
        x[:, -RELEASE:] *= np.linspace(1, 0, RELEASE)
        loud = envelope(x, 0.03)
        takes.setdefault((p, v), []).append((x / loud.max(), int(np.argmax(loud > loud.max() / 2))))
    return takes


def seated(out, notes, pan, gain):
    lowest = 440 * 2 ** ((min(p for _, _, p in notes) - 69) / 12)
    out = sosfilt(butter(2, 0.7 * lowest, "highpass", fs=SR, output="sos"), out, axis=1)
    out = sosfilt(butter(1, DISTANCE, fs=SR, output="sos"), out, axis=1)
    mid, side, angle = out.mean(0), (out[0] - out[1]) * 0.3, (pan + 1) * np.pi / 4
    return np.stack([np.cos(angle) * mid * 2**0.5 + side, np.sin(angle) * mid * 2**0.5 - side]) * 10 ** (gain / 20)


def bounce(notes, seat, clock, dynamics, total, rng):
    sfz, pan, gain = SEATS[seat]
    takes = hits(VSCO / sfz, sorted({p for _, _, p in notes}))
    out, struck = np.zeros((2, total)), Counter()
    for s, _, p in notes:
        mark = np.interp(s, *zip(*dynamics))
        colour = np.clip((mark - 46) / 36, 0, 1) * np.pi / 2
        level = 10 ** ((0.4 * (mark - 64) - (0 if s % 1 == 0 else 2.5) + rng.normal(0, 0.7)) / 20)
        begin = int((np.interp(s, *clock) + rng.normal(0, 0.005)) * SR)
        for v, weight in ((SOFT, np.cos), (LOUD, np.sin)):
            x, ready = takes[p, v][struck[p] % 2]
            at = begin - ready
            first, last = max(0, -at), min(x.shape[1], total - at)
            out[:, at + first : at + last] += x[:, first:last] * level * weight(colour)
        struck[p] += 1
    return seated(out, notes, pan, gain)


def play(notes, seat, clock, dynamics, total, rng):
    sfz, pan, gain = SEATS[seat]
    takes = recordings(VSCO / sfz, sorted({p for _, _, p in notes}))
    starts, ends = {s for s, _, _ in notes}, {s + d for s, d, _ in notes}
    when = {beat: int((np.interp(beat, *clock) + rng.normal(0, 0.008)) * SR) for beat in sorted(starts | ends)}
    mark = np.interp(np.interp(np.arange(total) / SR, *clock[::-1]), *zip(*dynamics))
    level = 10 ** (0.4 * (mark - 64) / 20)
    colour = np.clip((mark - 46) / 36, 0, 1) * np.pi / 2
    out, aim = np.zeros((2, total)), np.full(total, 1e-9)
    for s, d, p in notes:
        joined, held = s in ends, s + d in starts
        begin, stop = when[s], when[s + d]
        head, tail = JOIN // 2 if joined else 0, JOIN // 2 if held else RELEASE
        rise, fall = JOIN if joined else int(0.1 * SR), JOIN if held else RELEASE
        for v, weight in ((SOFT, np.cos), (LOUD, np.sin)):
            x, lead = stroke(takes[p, v], joined, stop - begin + head + tail + int(0.3 * SR), rng)
            at = begin - head if joined else begin + int(0.05 * SR) - lead
            n = min(stop + tail, total) - at
            shape = swell(d, n, joined, held) * level[at : at + n] * weight(colour[at : at + n])
            shape[:rise] *= np.sin(np.linspace(0, np.pi / 2, rise))
            shape[n - fall :] *= np.cos(np.linspace(0, np.pi / 2, fall)) ** (1 if held else 2)
            out[:, at : at + n] += x[:, :n] * shape
            aim[at : at + n] += shape**2
    out *= np.clip(np.sqrt(aim) / envelope(out, 0.3), 0.5, 2) ** 0.7
    return seated(out, notes, pan, gain)


def strings(parts, clock, dynamics, total, seed=1):
    how = lambda seat: bounce if seat.endswith("_short") else play
    return sum(how(seat)(notes, seat, clock, dynamics, total, np.random.default_rng([seed, i])) for i, (seat, notes) in enumerate(parts.items()))
