import argparse
import json
import subprocess
from pathlib import Path

import soundfile as sf
from miditoolkit import MidiFile

from kanadeus import bowed, ear, mix, sound
from kanadeus.perform import clock, expressive, pianist_transformer, steady
from kanadeus.reverb import room
from kanadeus.score import read_dynamics, read_parts, read_score, read_settings, to_midi

p = argparse.ArgumentParser(description="楽譜 → 演奏 → 音 → ミックス → 測定")
p.add_argument("work", type=Path)
p.add_argument("--seed", type=int, default=1, help="番号を変えると、ai の弾き方が変わる")
p.add_argument("--performer", choices=["ai", "steady", "both"], default="both", help="ai=演奏 AI と直し、steady=AI なし")
p.add_argument("--sound", choices=sound.SOUNDS, default="moonlight")
p.add_argument("--replay", action="store_true", help="保存済みの AI の演奏を使い、弾き直さない")
p.add_argument("--mp3", action="store_true", help="wav と一緒に mp3 も書き出す")
a = p.parse_args()

out = a.work / "out"
out.mkdir(exist_ok=True)
tempo, score = read_score(a.work / "score.txt")
dynamics = read_dynamics(a.work / "score.txt")
settings = read_settings(a.work / "score.txt")
parts = read_parts(a.work / "score.txt")[1]
strings = {name: notes for name, notes in parts.items() if name in bowed.SEATS}
bass = [start for start, _, _ in parts.get("B", [])]


def ai():
    saved = out / f"pianist_transformer_{a.seed}.mid"
    if not a.replay:
        pianist_transformer(to_midi(tempo, score), a.seed).dump(str(saved))
    return expressive(score, tempo, MidiFile(str(saved)), dynamics)


takes = {"ai": (f"ai_{a.seed}", ai), "steady": ("steady", lambda: steady(score, tempo, dynamics=dynamics, turns=bass, sway=settings["sway"]))}
for name in ["steady", "ai"] if a.performer == "both" else [a.performer]:
    label, perform = takes[name]
    notes, pedals = perform()
    audio = mix.narrow(room(sound.SOUNDS[a.sound](notes, pedals), sound.SR))
    if strings:
        stems = bowed.strings(strings, clock(score, notes), dynamics or [(0, 54)], audio.shape[1])
        audio += mix.under(room(stems, sound.SR, amount_db=-5), audio, sound.SR, settings["strings"])
    audio = mix.level(mix.finish(audio, sound.SR), sound.SR)
    wav = out / f"{label}_{a.sound}.wav"
    sf.write(wav, audio.T, sound.SR, subtype="PCM_24")
    mp3 = wav.with_suffix(".mp3")
    mp3.unlink(missing_ok=True)
    if a.mp3:
        subprocess.run(["ffmpeg", "-v", "error", "-i", wav, "-b:a", "256k", mp3], check=True)
    print(wav, json.dumps(ear.listen(wav, score[-1][0] * 60 / tempo), ensure_ascii=False), flush=True)
