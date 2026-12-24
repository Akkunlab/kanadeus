import ctypes
from pathlib import Path

import numpy as np
from scipy.signal import butter, sosfilt

LIB = Path(__file__).resolve().parent.parent / "vendor/airwindows/verbity2.so"


def airwindows(audio, size=0.4, sustain=0.4, mulch=0.5):
    run = ctypes.CDLL(str(LIB)).verbity2
    run.argtypes = [np.ctypeslib.ndpointer(np.float64)] * 2 + [ctypes.c_int] + [ctypes.c_float] * 3
    left, right = (np.ascontiguousarray(c, dtype=np.float64).copy() for c in audio * 0.25)
    run(left, right, len(left), size, sustain, mulch)
    return np.stack([left, right])


def room(audio, sr, amount_db=-8.9):
    audio = sosfilt(butter(2, 30, "highpass", fs=sr, output="sos"), audio, axis=1)
    wet = airwindows(audio)
    return audio + wet * 10 ** (amount_db / 20) * np.sqrt(np.mean(audio**2) / np.mean(wet**2))
