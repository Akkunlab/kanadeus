import numpy as np
import pyloudnorm as pyln


def narrow(audio, amount=0.67):
    mid, side = (audio[0] + audio[1]) / 2, (audio[0] - audio[1]) / 2 * amount
    return np.stack([mid + side, mid - side])


def level(audio, sr, lufs=-23.0, peak_db=-1.0):
    gain = 10 ** ((lufs - pyln.Meter(sr).integrated_loudness(audio.T)) / 20)
    return audio * min(gain, 10 ** (peak_db / 20) / np.abs(audio).max())


def under(audio, lead, sr, db=-6.0):
    loudness = lambda x: pyln.Meter(sr).integrated_loudness(x.T)
    return audio * 10 ** ((loudness(lead) + db - loudness(audio)) / 20)


def finish(audio, sr, fade=3.0):
    n = int(fade * sr)
    audio = audio.copy()
    audio[:, -n:] *= np.linspace(1, 0, n) ** 2
    return audio
