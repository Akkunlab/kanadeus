"""鳴らす前に楽譜を調べる。旋律は R パートに書く"""

import argparse
import json
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from kanadeus.perform import clock, steady
from kanadeus.score import read_dynamics, read_parts, read_score, read_settings

NAMES = "C C# D Eb E F F# G Ab A Bb B".split()
RANGES = {"violin": (55, 86), "viola": (48, 86), "cello": (36, 77), "contrabass": (24, 60)}


def name(pitch):
    return f"{NAMES[pitch % 12]}{pitch // 12 - 1}"


def place(beat):
    return f"{int(beat // 4) + 1}:{round(beat % 4 + 1, 2):g}"


def struck_twice(piano):
    keys = defaultdict(list)
    for start, length, pitch in piano:
        keys[pitch].append((start, length))
    return [(a[0], f"{place(b[0])} {name(p)}") for p, v in keys.items() for a, b in zip(sorted(v), sorted(v)[1:]) if a[0] + a[1] > b[0] + 1e-6]


def out_of_range(parts):
    found = []
    for part, notes in parts.items():
        low, high = next((r for k, r in RANGES.items() if part.startswith(k)), (21, 108))
        found += [(s, f"{place(s)} {part} {name(p)}") for s, _, p in notes if not low <= p <= high]
    return found


def rubs(parts):
    notes = [(part, *n) for part, v in parts.items() for n in v if not part.endswith("_short")]
    found = []
    for i, (a, s, d, p) in enumerate(notes):
        for b, s2, d2, p2 in notes[i + 1 :]:
            together, gap = min(s + d, s2 + d2) - max(s, s2), abs(p - p2)
            if together >= 0.5 and gap in (1, 13, 25) or together >= 1 and gap == 11 and min(p, p2) < 45:
                found.append((max(s, s2), f"{place(max(s, s2))} {a} {name(p)} と {b} {name(p2)}（{together:g} 拍）"))
    return found


def stuck_pedal(path, piano, bass):
    settings = read_settings(path)
    notes, pedals = steady(piano, settings["tempo"], dynamics=read_dynamics(path), turns=bass, sway=settings["sway"])
    beats, seconds = clock(piano, notes)
    lifts = np.interp([t for t, v in pedals if v == 0], seconds, beats)
    return [(b, place(b)) for b in bass if not any(-0.15 < x - b < 0.35 for x in lifts)]


def line(notes):
    top = {}
    for start, length, pitch in notes:
        if start not in top or pitch > top[start][1]:
            top[start] = (length, pitch)
    return [(s, d, p) for s, (d, p) in sorted(top.items())]


def shape(melody):
    steps = np.array([b[2] - a[2] for a, b in zip(melody, melody[1:]) if b[0] - a[0] - a[1] < 1.6])
    size, high = np.abs(steps), max(melody, key=lambda n: n[2])
    bars = (melody[-1][0] - melody[0][0]) / 4
    zigzag = sum(1 for a, b in zip(steps, steps[1:]) if min(a, b) >= 3 or max(a, b) <= -3)
    late = sum(1 for s, d, _ in melody if s % 1 and s + d >= np.floor(s) + 1.25)
    over = sum(1 for s, d, _ in melody if s // 4 != (s + d - 1e-6) // 4)
    return (
        f"8 小節に {len(melody) / bars * 8:.0f} 音 / 隣へ {np.mean(size <= 2):.0%}、3 度 {np.mean((size > 2) & (size < 5)):.0%}、4 度以上 {np.mean(size >= 5):.0%}"
        f" / 飛び飛びに続く所 {zigzag} / 拍の裏から次の拍へ伸びる音 {late}、小節をまたぐ音 {over} / 幅 {high[2] - min(n[2] for n in melody)} 半音、山 {place(high[0])} {name(high[2])}"
    )


def phrases(notes, gap):
    out, last = [[]], None
    for start, end, pitch in notes:
        if last is not None and start - last > gap:
            out.append([])
        if not out[-1] or out[-1][-1][1] != pitch:
            out[-1].append((start, pitch))
        last = end
    return [np.array(p, float) for p in out if len(p) > 7]


def rhythm(times):
    steps = np.diff(times)
    return np.log(steps / steps.mean())


def read_songs(folder):
    songs = [json.loads(p.read_text(encoding="utf-8")) for p in sorted(folder.glob("*/song.json"))]
    return [(j.get("title") or "?", phrases([(n["s"], n["e"], n["m"]) for n in j["notes"]], 0.8)) for j in songs]


def look_alikes(melody, songs, least=7):
    found = []
    for mine in phrases([(s, s + d, p) for s, d, p in melody], 1.6):
        a = np.diff(mine[:, 1])
        for title, theirs in songs:
            for other in theirs:
                b = np.diff(other[:, 1])
                for i in range(len(a)):
                    for j in range(len(b)):
                        if a[i] != b[j] or i and j and a[i - 1] == b[j - 1]:
                            continue
                        n = 1
                        while i + n < len(a) and j + n < len(b) and a[i + n] == b[j + n]:
                            n += 1
                        if n >= least:
                            apart = np.abs(rhythm(mine[i : i + n + 1, 0]) - rhythm(other[j : j + n + 1, 0])).mean()
                            found.append((n, float(apart), title[:28], place(mine[i, 0]), float(other[j, 0])))
    return found


def report(path, songs):
    parts, piano = read_parts(path)[1], read_score(path)[1]
    tempo, melody = read_settings(path)["tempo"], line(parts["R"])
    beats = max(s + d for s, d, _ in piano)
    out = [f"== {path}", f"{beats / 4:g} 小節、約 {beats * 60 / tempo:.0f} 秒", "旋律: " + shape(melody)]
    problems = {
        "ピアノで同じ鍵が重なる所": struck_twice(piano),
        "楽器で出せない高さ": out_of_range(parts),
        "半拍以上、半音でぶつかる所": rubs(parts),
        "低音が変わるのにペダルを踏み替えない所": stuck_pedal(path, piano, [s for s, _, _ in parts.get("B", [])]),
    }
    out += [f"{title}: " + (" / ".join(dict.fromkeys(text for _, text in sorted(found))) or "なし") for title, found in problems.items()]
    if not songs:
        return out + ["似た曲: 調べていない（比べる歌を --songs で渡す）"]
    found = look_alikes(melody, songs)
    out.append(f"似た曲（{len(songs)} 曲と比べた。リズムの差は 0 なら同じ）:" + ("" if found else " なし"))
    near = sorted(found, key=lambda f: (-f[0], f[1]))[:2] + sorted(found, key=lambda f: f[1])[:2]
    return out + [f"  {n + 1} 音が同じ並び、リズムの差 {apart:.2f}、{title}（{where} から、相手は {second:.0f} 秒）" for n, apart, title, where, second in dict.fromkeys(near)]


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("scores", type=Path, nargs="+", metavar="score.txt")
    p.add_argument("--songs", type=Path, metavar="フォルダ", help='似ていないか比べる歌。<歌>/song.json に {"title": 題名, "notes": [{"s": 始まる秒, "e": 終わる秒, "m": 高さ（MIDI）}]}')
    a = p.parse_args()
    songs = read_songs(a.songs) if a.songs else []
    if a.songs and not songs:
        p.error(f"{a.songs} に <歌>/song.json が無い")
    for score in a.scores:
        print("\n".join(report(score, songs)), flush=True)
