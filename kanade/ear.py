import librosa
import numpy as np
import pyloudnorm as pyln


def listen(path, seconds=None):
    y, sr = librosa.load(path, sr=44100, mono=False, duration=seconds)
    y = np.atleast_2d(y)
    mono = y.mean(0)
    rms = 20 * np.log10(librosa.feature.rms(y=mono, frame_length=8192, hop_length=4410)[0] + 1e-7)
    rms = rms[rms > rms.max() - 50]
    spec = np.abs(librosa.stft(mono, n_fft=4096)) ** 2
    freq = librosa.fft_frequencies(sr=sr, n_fft=4096)
    side = 0.0 if len(y) < 2 else float(np.std(y[0] - y[1]) / (np.std(y[0] + y[1]) + 1e-9))
    band = lambda lo, hi: float(10 * np.log10(spec[(freq >= lo) & (freq < hi)].sum() / spec.sum() + 1e-12))
    return {
        "音量LUFS": round(float(pyln.Meter(sr).integrated_loudness(y.T)), 1),
        "最大dB": round(float(20 * np.log10(np.abs(y).max() + 1e-9)), 1),
        "強弱の幅dB": round(float(np.percentile(rms, 95) - np.percentile(rms, 10)), 1),
        "明るさHz": int(np.median(librosa.feature.spectral_centroid(S=np.sqrt(spec), sr=sr))),
        "低音dB": round(band(20, 200), 1),
        "高音dB": round(band(4000, 20000), 1),
        "左右の広がり": round(side, 2),
    }
