import tempfile
from pathlib import Path

import numpy as np
from pysfizz import Synth

SR = 48000
BLOCK = 256
ROOT = Path(__file__).resolve().parent.parent
SALAMANDER = ROOT / "sounds/salamander/SalamanderGrandPianoV3Retuned.sfz"
MOONLIGHT = ROOT / "sounds/moonlight/sfz_daw/Moonlight-SalamanderGrandPiano_treble1.0db.Recommended.sfz"
PEDAL_RESONANCE, RELEASE_LENGTH = 23, 72


def load(sfz):
    # 録音を少しずつ読む既定のままだと、読み込みが描画に追いつかず、毎回違う音が途中で消える。全部をメモリに載せて鳴らす
    if not sfz.exists():
        raise FileNotFoundError(f"録音が無い（取り方は README.md）: {sfz}")
    synth = Synth(SR, BLOCK)
    with tempfile.NamedTemporaryFile("w", dir=sfz.parent, suffix=".sfz") as f:
        f.write(f'<control> hint_ram_based=1\n#include "{sfz.name}"\n')
        f.flush()
        if not synth.load_sfz_file(f.name):
            raise RuntimeError(f"音源を読めない: {sfz}")
    return synth._synth


def sfizz(notes, pedals, tail=6.0, sfz=SALAMANDER, controls=()):
    s = load(sfz)
    s.set_num_voices(256)
    events = [(0.0, -1, "cc", number, value) for number, value in controls]
    events += [(t, 0, "cc", 64, v) for t, v in pedals]
    for start, end, pitch, vel in notes:
        events += [(end, 1, "note_off", pitch, 0), (start, 2, "note_on", pitch, vel)]
    events.sort()
    total = int((max(n[1] for n in notes) + tail) * SR)
    blocks, i = [], 0
    for at in range(0, total, BLOCK):
        while i < len(events) and events[i][0] * SR < at + BLOCK:
            t, _, kind, a, b = events[i]
            getattr(s, kind)(max(0, int(t * SR) - at), a, b)
            i += 1
        blocks.append(np.array(s.render_block()))
    return np.concatenate(blocks, axis=1)


def moonlight(notes, pedals):
    return sfizz(notes, pedals, sfz=MOONLIGHT, controls=[(PEDAL_RESONANCE, 75), (RELEASE_LENGTH, 64)])


SOUNDS = {"salamander": sfizz, "moonlight": moonlight}
