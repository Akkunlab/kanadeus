<div align="center">

# kanadeus

**AI が書いた曲を、本物の楽器の録音で鳴らす。**

楽譜のテキストからピアノと弦の曲を wav にする道具と、AI に作曲の進め方を教える手順書。

[![Python](https://img.shields.io/badge/Python-3.11-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![Claude Code](https://img.shields.io/badge/Claude_Code-Skill-D97757?logo=claude&logoColor=white)](skills/composing-music/SKILL.md)
[![License: MIT](https://img.shields.io/badge/License-MIT-green)](LICENSE)

</div>

---

- **楽譜はただのテキスト** — `C5:1.5 D5:.5` のように音名と拍数を書く。AI が書けて、人が読めて、直した所が差分で見える
- **鳴るのは本物の楽器** — グランドピアノと、バイオリン・ビオラ・チェロ・コントラバスの録音を使う。シンセサイザーの音は使わない
- **同じ楽譜からは同じ音** — 作り直しても変わらない。1 か所だけ変えて聴き比べれば、何が効いたかが分かる
- **選ぶのは人の耳** — 手順書は AI に候補を何本も書かせ、どれがどれかを伏せて渡させる。AI が測るのは、音割れや、ほかの曲に似すぎていないかだけ

## しくみ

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

楽譜・演奏・音・残響・ミックスは分かれていて、どれか 1 つだけを差し替えられます。AI が新しくなっても、道具はそのまま使えます。

## クイックスタート

必要なもの: Linux（Windows なら WSL） / [uv](https://docs.astral.sh/uv/) / Git / g++ / curl / unzip / 空き 5GB / メモリ 8GB

**1. 取ってきて、残響を組み立てる**

```sh
git clone https://github.com/Akkunlab/kanadeus.git
cd kanadeus
uv sync
(cd vendor/airwindows && g++ -O2 -shared -fPIC -w -o verbity2.so shim.cpp Verbity2.cpp Verbity2Proc.cpp)
```

**2. 楽器の録音を取る**

大きいので、このリポジトリには入れていません。ピアノが 833MB、弦が 285MB です。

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

AI が書いた 8 小節の曲が、`example/out/steady_moonlight.wav` にできます。

**4. AI に曲を頼む**

[Claude Code](https://claude.com/claude-code) に手順書をつなぎます。

```sh
mkdir -p ~/.claude/skills
ln -s "$PWD/skills/composing-music" ~/.claude/skills/composing-music
```

「雨上がりの朝のような、静かな曲を作って」のように頼むと、メロディーの候補を何本か作るところから始まります。曲の置き場所など自分だけの決まりは、手順書と同じフォルダの `local.md` に書いておくと、AI が先に読みます（Git には入りません）。

### うまく動かないとき

- **ピアノの録音のダウンロードが遅い** — archive.org は遅いことがある（300KB/秒なら約 45 分）。[配布ページ](https://www.ir.isas.jaxa.jp/~cyamauch/AccurateSalamander/)の Moonlight-Salamander V6.3 は、InfiniCLOUD からも取れる
- **「録音が無い」と出る** — `sounds/moonlight/sfz_daw/` と `sounds/vsco2/ViolinEnsSusVib.sfz` があるか、1 段深いフォルダに入っていないかを確かめる
- **`verbity2.so` が開けないと出る** — 手順 1 の `g++` の行を実行する
- **弦が聞こえない** — 行の頭の名前が、下の表のとおりかを確かめる。表に無い小文字の名前は、エラーにならずに読み飛ばされる

## 楽譜の書き方

曲のフォルダに `score.txt` を置きます。フォルダの場所はどこでもよく、できた音はその中の `out/` に入ります。次は [example/score.txt](example/score.txt) の一部です。

```text
tempo 76
dyn 1:p 4:mp 6:f 8:p

R C5:1.5 D5:.5 A4:2 | r:1 G4:.5 A4:.5 C5:1 E5:1 | F5:1.5 E5:.5 A4:2 | r:1 F4:.5 A4:.5 D5:2
B F2:4 | E2:4 | D2:4 | Bb1:4
violin F4:4 | G4:4 | F4:4 | D4:4
```

| 書き方 | 意味 |
| --- | --- |
| `C4:1.5` | 音名・オクターブ・拍数。`C4` が真ん中のド。半音は `F#4` `Bb3` |
| `C4+E4+G4:2` | 和音 |
| `r:1` | 休み |
| `\|` | 小節の区切り。1 小節は 4 拍 |
| `G4:4~ \| G4:2` | 小節をまたいで伸ばす |
| `#` で始まる行 | メモ |

| 行の頭 | 意味 |
| --- | --- |
| `R` `M` `L` など、大文字の名前 | ピアノ。旋律は `R` に書く |
| `B` | ピアノの低音。次の低音まで残り、変わる所でペダルを踏み替える。無ければ小節の頭で踏み替える |
| `violin` `violin2` `viola` `viola2` `cello` `cello2` `contrabass` | 弦。弓で伸ばす音 |
| `violin_short` `viola_short` `cello_short` | 弦。弓を弾ませた短い音で、刻みに使う。鳴る長さは録音で決まる |
| `tempo 76` | 1 分の拍数。書かなければ 72 |
| `dyn 1:p 4:mp` | 強弱。`小節:記号` で、`ppp` から `ff` まで。間はなめらかにつながる |
| `sway .02` | 4 小節ごとに少しゆるむ量。書かなければ .1。刻みの強い曲は小さくする |
| `strings -1` | 弦の大きさ。ピアノとの差（dB）で、書かなければ -6 |

同じ名前の行は何度書いてもよく、前の続きとして読みます。

## 弾き方の選び方

`make.py` の `--performer` で選びます。付けなければ両方を作ります。

| 名前 | 弾き方 |
| --- | --- |
| `steady` | 決まった規則で弾く。旋律を前に出し、4 小節ごとに少しゆるむ |
| `ai` | 演奏 AI の Pianist Transformer が、強弱と間を付ける。`--seed 3` のように番号を変えると弾き方も変わる。`--replay` を付けると、前の演奏のまま音だけを作り直す |

`ai` を使うときは、モデル（259MB）も取ります。

```sh
uv run hf download yhj137/pianist-transformer-rendering --local-dir models/pianist
uv run make.py example --performer ai
```

mp3 も要るときは `--mp3` を付けます（ffmpeg が要ります）。

## できないこと

- 拍子は 4/4 だけ
- 楽器はピアノと弦だけ。歌・管楽器・打楽器は鳴らせない
- 動くことを確かめたのは Linux（WSL2）だけ
- 2 分半の曲で、約 1 分半とメモリ 3.4GB がかかる

## 開発

```
make.py            楽譜から wav までを通して作り、音量や明るさを測る
kanadeus/
├── score.py       楽譜を読む
├── perform.py     演奏。steady の規則と、演奏 AI の出力の直し
├── align.py       楽譜の音と、弾いた音を対応させる
├── sound.py       ピアノの録音を鳴らす
├── bowed.py       弦の録音をつないで弾く。左右の位置と大きさは SEATS
├── reverb.py      残響
├── mix.py         左右の広がり・音量・終わりの消え方
└── ear.py         測定
skills/            AI に渡す手順書と、楽譜を調べる・音を測る・順番を伏せる道具
example/           例の曲
vendor/            同梱しているほかの人のコード
```

演奏は `make.py` の `takes` に、ピアノの音は `sound.py` の `SOUNDS` に関数を足すと、引数で選べるようになります。演奏 AI の出力には、必ず 3 つの直しを通します。

- `fit_tempo` — 楽譜の速さに合わせ、早く切れた音を楽譜の長さまで伸ばす
- `clear_pedal` — 音が濁る所でペダルを踏み替える
- `soften` — 強すぎる音を抑える

## 出典・ライセンス

kanadeus のコードは [MIT](LICENSE) です。録音とモデルは、それぞれの配布元の条件に従います。

| 使っている物 | 作者 | ライセンス |
| --- | --- | --- |
| ピアノの録音 [Moonlight-Salamander Grand Piano V6.3](https://www.ir.isas.jaxa.jp/~cyamauch/AccurateSalamander/) | Chisato Yamauchi | [CC BY 3.0](https://creativecommons.org/licenses/by/3.0/) |
| その元の録音 [Salamander Grand Piano](https://freepats.zenvoid.org/Piano/acoustic-grand-piano.html) | Alexander Holm | [CC BY 3.0](https://creativecommons.org/licenses/by/3.0/) |
| 弦の録音 [VSCO 2 Community Edition](https://versilian-studios.com/vsco-community/) | Versilian Studios / Sam Gossner、Ivy Audio / Simon Dalzell | CC0 1.0 |
| 残響 [Airwindows](https://github.com/airwindows/airwindows) の Verbity2（同梱） | Chris Johnson | MIT |
| 演奏 AI [Pianist Transformer](https://github.com/yhj137/PianistTransformer)（コードだけ同梱） | Hong-Jie You ほか | Apache-2.0 |
| 録音を鳴らす [sfizz](https://sfztools.github.io/sfizz/) と [pysfizz](https://github.com/tiianhk/pysfizz) | SFZTools、Haokun Tian | BSD-2-Clause |

同梱したコードの版と、変えた所は [vendor/README.md](vendor/README.md) にあります。

### できた曲を公開するとき

ピアノの録音は、作者の表示が必要です。弦は義務ではありませんが、作者が表示とリンクを頼んでいます。次の文をそのまま使えます。

```text
Piano: Moonlight-Salamander Grand Piano V6.3 by Chisato Yamauchi, based on Salamander Grand Piano by Alexander Holm (CC BY 3.0)
https://www.ir.isas.jaxa.jp/~cyamauch/AccurateSalamander/
https://creativecommons.org/licenses/by/3.0/

Strings: VSCO 2 Community Edition by Versilian Studios / Sam Gossner and Ivy Audio / Simon Dalzell (CC0)
https://versilian-studios.com/vsco-community/
```

演奏 AI は、仕上げの学習に非商用の条件が付いたデータ（[ASAP](https://github.com/fosfrancesco/asap-dataset)）を使っています。仕事で使う曲は、条件を確かめるか、`--performer steady` で作ってください。
