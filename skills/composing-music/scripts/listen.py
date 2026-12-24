"""できた wav（out/steady_moonlight.wav）を測る。listen.py <曲のフォルダ> ..."""

import sys
from pathlib import Path

import numpy as np
import pyloudnorm as pyln
import soundfile as sf

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from kanadeus.perform import clock, steady
from kanadeus.score import read_dynamics, read_parts, read_score, read_settings


def db(x):
    return 10 * np.log10(np.mean(np.square(x)) + 1e-12)


def report(work):
    score, wav = work / "score.txt", work / "out/steady_moonlight.wav"
    settings, parts, piano = read_settings(score), read_parts(score)[1], read_score(score)[1]
    notes, _ = steady(piano, settings["tempo"], dynamics=read_dynamics(score), turns=[s for s, _, _ in parts.get("B", [])], sway=settings["sway"])
    beats, seconds = clock(piano, notes)
    x, sr = sf.read(wav)
    bars = int(max(s + d for s, d, _ in piano) / 4)
    edges = np.interp(np.arange(bars + 1) * 4, beats, seconds)
    stamp = lambda t: f"{int(t // 60)}:{t % 60:04.1f}"
    levels = [db(x[int(a * sr) : int(b * sr)]) for a, b in zip(edges, edges[1:])]
    hop = np.arange(0, edges[-1] - 1, 0.1)
    loud = np.array([db(x[int(t * sr) : int((t + 0.4) * sr)]) for t in hop])
    fall = loud[8:] - loud[:-8]
    deep = [i for i in range(len(fall)) if hop[i] < edges[-3] and fall[i] < -9 and fall[i] == fall[max(0, i - 6) : i + 7].min()]
    silent = [stamp(t) for t, v in zip(hop, loud) if v < loud.max() - 45]
    where = lambda t: f"{stamp(t)}（{int(np.interp(t, seconds, beats) // 4) + 1} 小節）"
    out = [
        f"== {work}",
        f"{len(x) / sr:.1f} 秒、{pyln.Meter(sr).integrated_loudness(x):.1f} LUFS、最大 {20 * np.log10(np.abs(x).max()):.1f} dB、音割れ {int((np.abs(x) >= 0.999).sum())}",
        "0.8 秒で 9dB 以上、急に落ちる所: " + (" / ".join(f"{where(hop[i])} {fall[i]:.0f}dB" for i in deep) or "なし"),
        "途中の無音: " + (" / ".join(silent) or "なし"),
        "小節ごとの大きさ（小節 始まる時刻 dB）:",
    ]
    return out + ["  " + "  ".join(f"{b + 1} {stamp(edges[b])} {levels[b]:.0f}" for b in range(i, min(i + 8, bars))) for i in range(0, bars, 8)]


if __name__ == "__main__":
    for arg in sys.argv[1:]:
        print("\n".join(report(Path(arg))), flush=True)
