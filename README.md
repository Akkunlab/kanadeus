<div align="center">

# kanadeus

**AI が書いた曲を、本物の楽器の録音で鳴らす。**

楽譜のテキストからピアノと弦の曲を wav にする道具と、AI に作曲の進め方を教える手順書。

[![Python](https://img.shields.io/badge/Python-3.11-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![Claude Code](https://img.shields.io/badge/Claude_Code-Skill-D97757?logo=claude&logoColor=white)](skills/composing-music/SKILL.md)
[![License: MIT](https://img.shields.io/badge/License-MIT-green)](LICENSE)

</div>

https://github.com/user-attachments/assets/bc33fbe5-c9fb-4748-bce4-368e8eec5fd9

AI が書いて、この道具で鳴らした曲です。再生して、スピーカーの印を押すと音が出ます。

- **楽譜はただのテキスト** — AI が書けて、人が読める
- **鳴るのは本物の楽器** — グランドピアノと、バイオリン・ビオラ・チェロ・コントラバスの録音
- **同じ楽譜からは同じ音** — 1 か所だけ変えて、聴き比べられる
- **選ぶのは人の耳** — AI は候補を何本も書き、どれがどれかを伏せて渡す

```mermaid
flowchart LR
    SCORE["楽譜<br/>音名と拍数のテキスト"] --> PLAY["演奏<br/>強弱・ゆれ・ペダル"]
    PLAY --> PIANO["ピアノの録音"]
    PLAY --> BOWED["弦の録音"]
    PIANO --> MIX["残響・ミックス"]
    BOWED --> MIX
    MIX --> WAV["wav"]
    WAV -. "人が聴いて選び、AI が直す" .-> SCORE
```

## 使い方

Linux（Windows なら WSL）で動きます。[uv](https://docs.astral.sh/uv/)・Git・g++・curl・unzip と、空き 5GB が要ります。

**1. 取ってきて、組み立てる**

```sh
git clone https://github.com/Akkunlab/kanadeus.git
cd kanadeus
uv sync
(cd vendor/airwindows && g++ -O2 -shared -fPIC -w -o verbity2.so shim.cpp Verbity2.cpp Verbity2Proc.cpp)
```

**2. 楽器の録音を取る**（ピアノ 833MB、弦 285MB）

```sh
mkdir -p sounds
curl -L -o moonlight.zip https://archive.org/download/httpswww.ir.isas.jaxa.jpcyamauchaccuratesalamander/MoonlightSalamanderGrandPianoV6.3_48khz24bit_flac.zip
unzip -q moonlight.zip -d sounds/moonlight && rm moonlight.zip

git clone --depth 1 --branch SFZ --filter=blob:none --sparse https://github.com/sgossner/VSCO-2-CE.git sounds/vsco2
git -C sounds/vsco2 sparse-checkout set \
  'Strings/Violin Section/susVib' 'Strings/Violin Section/Spic' \
  'Strings/Viola Section/susvib' 'Strings/Viola Section/spic' \
  'Strings/Cello Section/susvib' 'Strings/Cello Section/spic' \
  'Strings/Solo Contrabass/SusVib'
```

**3. 例の曲を鳴らす**

```sh
uv run make.py example --performer steady
```

8 小節の曲が、`example/out/steady_moonlight.wav` にできます。

**4. AI に曲を頼む**

```sh
mkdir -p ~/.claude/skills
ln -s "$PWD/skills/composing-music" ~/.claude/skills/composing-music
```

[Claude Code](https://claude.com/claude-code) に「雨上がりの朝のような、静かな曲を作って」のように頼みます。

## 楽譜の書き方

```text
tempo 76
dyn 1:p 4:mp 6:f 8:p

R C5:1.5 D5:.5 A4:2 | r:1 G4:.5 A4:.5 C5:1 E5:1
B F2:4 | E2:4
violin F4:4 | G4:4
```

`C5:1.5` は音名と拍数、`R` は旋律、`B` は低音、`dyn` は強弱です。全部の書き方は [docs/score.md](docs/score.md) にあります。

## 演奏 AI に弾かせる

`steady` は決まった規則で弾きます。`ai` にすると、演奏 AI の Pianist Transformer（259MB）が強弱と間を付けます。

```sh
uv run hf download yhj137/pianist-transformer-rendering --local-dir models/pianist
uv run make.py example --performer ai
```

## 出典・ライセンス

kanadeus のコードは [MIT](LICENSE) です。録音とモデルは、それぞれの配布元の条件に従います。同梱したコードと、演奏 AI の学習データの条件は [vendor/README.md](vendor/README.md) にあります。

| 使っている物 | 作者 | ライセンス |
| --- | --- | --- |
| ピアノの録音 [Moonlight-Salamander Grand Piano V6.3](https://www.ir.isas.jaxa.jp/~cyamauch/AccurateSalamander/) | Chisato Yamauchi | [CC BY 3.0](https://creativecommons.org/licenses/by/3.0/) |
| その元の録音 [Salamander Grand Piano](https://freepats.zenvoid.org/Piano/acoustic-grand-piano.html) | Alexander Holm | [CC BY 3.0](https://creativecommons.org/licenses/by/3.0/) |
| 弦の録音 [VSCO 2 Community Edition](https://versilian-studios.com/vsco-community/) | Versilian Studios / Sam Gossner、Ivy Audio / Simon Dalzell | CC0 1.0 |
| 残響 [Airwindows](https://github.com/airwindows/airwindows) の Verbity2（同梱） | Chris Johnson | MIT |
| 演奏 AI [Pianist Transformer](https://github.com/yhj137/PianistTransformer)（コードだけ同梱） | Hong-Jie You ほか | Apache-2.0 |
| 録音を鳴らす [sfizz](https://sfztools.github.io/sfizz/) と [pysfizz](https://github.com/tiianhk/pysfizz) | SFZTools、Haokun Tian | BSD-2-Clause |

できた曲を公開するときは、録音の作者の表示を付けてください。次の文をそのまま使えます。

```text
Piano: Moonlight-Salamander Grand Piano V6.3 by Chisato Yamauchi, based on Salamander Grand Piano by Alexander Holm (CC BY 3.0)
https://www.ir.isas.jaxa.jp/~cyamauch/AccurateSalamander/
https://creativecommons.org/licenses/by/3.0/

Strings: VSCO 2 Community Edition by Versilian Studios / Sam Gossner and Ivy Audio / Simon Dalzell (CC0)
https://versilian-studios.com/vsco-community/
```
