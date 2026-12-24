import re
from miditoolkit import Instrument, MidiFile, Note, TempoChange

TPB = 500
MARKS = {"ppp": 32, "pp": 38, "p": 46, "mp": 54, "mf": 64, "f": 76, "ff": 88}
SETTINGS = {"tempo": 72.0, "sway": 0.1, "strings": -6.0}
PC = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}


def midi_number(name):
    m = re.fullmatch(r"([A-G])([#b]?)(-?\d)", name)
    if not m:
        raise ValueError(f"音名が読めない: {name}")
    return PC[m[1]] + {"#": 1, "b": -1, "": 0}[m[2]] + 12 * (int(m[3]) + 1)


def read_settings(path):
    found = dict(SETTINGS)
    for line in open(path, encoding="utf-8"):
        head, _, body = line.strip().partition(" ")
        if head in SETTINGS:
            found[head] = float(body)
    return found


def read_parts(path):
    pos, parts, held = {}, {}, {}
    for line in open(path, encoding="utf-8"):
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        head, body = line.split(None, 1)
        if head == "dyn" or head in SETTINGS:
            continue
        notes = parts.setdefault(head, [])
        for bar in body.split("|"):
            length = 0.0
            for token in bar.split():
                names, beats = token.rsplit(":", 1)
                tie, beats = beats.endswith("~"), float(beats.rstrip("~"))
                start = pos.get(head, 0.0)
                before, held[head] = held.get(head, {}), {}
                for pitch in [] if names == "r" else map(midi_number, names.split("+")):
                    first, longer = before.pop(pitch, (start, 0.0))
                    note = (first, longer + beats)
                    if tie:
                        held[head][pitch] = note
                    else:
                        notes.append((*note, pitch))
                if before:
                    raise ValueError(f"{head} の ~ の次に同じ音が無い: {bar.strip()}")
                pos[head] = start + beats
                length += beats
            if abs(length - 4) > 1e-6:
                raise ValueError(f"{head} の小節が 4 拍でない（{length}）: {bar.strip()}")
    if any(held.values()):
        raise ValueError("曲の終わりに ~ が残っている")
    if len(set(pos.values())) != 1:
        raise ValueError(f"パートの長さが違う: {pos}")
    return read_settings(path)["tempo"], {head: sorted(notes) for head, notes in parts.items()}


def read_score(path):
    tempo, parts = read_parts(path)
    return tempo, sorted(n for head, notes in parts.items() if head.isupper() for n in notes)


def read_dynamics(path):
    marks = []
    for line in open(path, encoding="utf-8"):
        if line.startswith("dyn "):
            marks += [(4 * (int(bar) - 1), MARKS[mark]) for bar, mark in (x.split(":") for x in line.split()[1:])]
    return sorted(marks)


def to_midi(tempo, notes, velocity=64):
    mid = MidiFile(ticks_per_beat=TPB)
    mid.tempo_changes = [TempoChange(tempo, 0)]
    inst = Instrument(program=0, name="Piano")
    inst.notes = [Note(velocity, p, round(s * TPB), round((s + d) * TPB)) for s, d, p in notes]
    mid.instruments = [inst]
    mid.max_tick = max(n.end for n in inst.notes) + TPB
    return mid
