"""候補の順を混ぜ、番号だけの wav（16 bit）にする。答えは、渡すフォルダの外の <置き場>_key.json。blind.py <置き場> <曲のフォルダ> ..."""

import json
import random
import subprocess
import sys
from pathlib import Path

place, works = Path(sys.argv[1]), [Path(w) for w in sys.argv[2:]]
answers = place.with_name(place.name + "_key.json")
if answers.exists():
    sys.exit(f"前の答えがある。別の置き場にする: {answers}")
place.mkdir(parents=True, exist_ok=True)
random.SystemRandom().shuffle(works)
key = {}
for number, work in enumerate(works, 1):
    key[str(number)] = work.name
    source, target = work / "out/steady_moonlight.wav", place / f"{number}.wav"
    subprocess.run(["ffmpeg", "-v", "error", "-n", "-i", source, "-af", "aresample=osf=s16:dither_method=triangular", "-c:a", "pcm_s16le", target], check=True)
answers.write_text(json.dumps(key, ensure_ascii=False) + "\n", encoding="utf-8")
print(f"{len(works)} 本を {place} に置いた（答えは {answers}。順位をもらうまで本人に言わない）")
