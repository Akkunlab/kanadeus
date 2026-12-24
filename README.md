# kanade

作品に入れる音楽を、コードから作るための小さな部品。楽譜・演奏・音・ミックスを分け、どれか 1 つだけ差し替えられる。

```sh
.venv/bin/python make.py <曲のフォルダ> --seed 3            # AI なし（steady）と AI あり（ai）の 2 本を作って測る
.venv/bin/python make.py <曲のフォルダ> --seed 3 --replay   # 保存済みの AI の演奏を使い、弾き直さない
```

| 段 | ファイル | 今の中身 |
| --- | --- | --- |
| 楽譜 | `<曲のフォルダ>/score.txt` | 音名と拍数のテキスト |
| 演奏 | `kanade/perform.py` | `ai`: Pianist Transformer（Apache 2.0、`vendor/` に同梱）＋直し / `steady`: AI なしの決まり |
| 音 | `kanade/sound.py` | sfizz ＋ Moonlight-Salamander V6.3（CC BY 3.0。曲を出すときは Chisato Yamauchi と Alexander Holm の表示が要る）。`--sound salamander` で元の音源 |
| 弦 | `kanade/bowed.py` | VSCO 2 Community Edition（CC0。義務ではないが、作者が Versilian Studios / Sam Gossner と Ivy Audio / Simon Dalzell の表示と配布元へのリンクを頼んでいる）の録音をつないで弾く。速さはピアノの演奏に、大きさは `dyn` に付いていく |
| 残響 | `kanade/reverb.py` | Airwindows Verbity2（MIT、`vendor/` に同梱） |
| ミックス | `kanade/mix.py` | 左右の広がり・音量・終わりの消え方 |
| 測定 | `kanade/ear.py` | 音量・強弱・明るさ・広がり。美しさは測れないので、最後は人が聴いて選ぶ |

- 強弱は `score.txt` に `dyn 1:pp 16:mp 32:f` のように「小節:記号」で書く（`ppp`〜`ff`。間はなめらかにつなぐ）。書かなければ、`steady` は音の厚みと高さで決め、`ai` は演奏 AI に任せる
- パート名が大文字（`R` `M` `L`）ならピアノ、`violin` `violin2` `viola` `cello` `contrabass` なら弦。弦のパートが無い曲はピアノだけで鳴る
- `violin_short` `viola_short` `cello_short` は、弓を弾ませて短く弾く音。刻みに使う。鳴る長さは録音で決まり、楽譜の長さでは変わらない
- 曲ごとの設定も `score.txt` に 1 行ずつ書く: `tempo 96`（速さ）、`sway .02`（4 小節ごとのゆるみ。書かなければ .1。刻みの強い曲は小さく）、`strings -1`（弦をピアノよりどれだけ小さくするか、dB。書かなければ -6）
- 小節をまたぐ音は `G4:4~ | G4:2` のように `~` でつなぐ
- `steady` は、ペダルを小節の頭で踏み替える。1 小節に和音が 2 つ以上ある曲は、ピアノの低音を `B` というパートに分けて書く。低音は次の低音まで残り、ペダルはそこで踏み替わる
- 弦のパートごとの大きさと左右の位置は、`bowed.py` の `SEATS` で変える
- 演奏は `make.py` の `takes`、音は `sound.py` の `SOUNDS` に関数を足すと選べる
- AI の演奏には必ず 3 つの直しを通す: 楽譜の長さまで伸ばす（`fit_tempo` の `hold`）、濁る所でペダルを踏み替える（`clear_pedal`）、強すぎる音を抑える（`soften`）
- 演奏 AI の学習データ（ASAP）は非商用の条件つき。大きな商用の仕事で使う前に確認し、避けたいときは `--performer steady`
- 演奏モデルは曲を速く弾くため、`fit_tempo` が楽譜の速さに合わせて全体を伸ばす。間の取り方の比率は残る
- 曲のフォルダはここに置かず、曲を使う側に置く。できた音は、曲のフォルダの `out/` に wav で出る
- mp3 も要るときは `--mp3` を付ける（`ffmpeg` が要る）。付けずに作り直すと、前の音の mp3 は消える
- 選んだ版と理由は `<曲のフォルダ>/choices.md` に 1 行ずつ残す

## 準備

Python の部品を入れ、残響を組み立てる。

```sh
uv sync
(cd vendor/airwindows && g++ -O2 -shared -fPIC -w -o verbity2.so shim.cpp Verbity2.cpp Verbity2Proc.cpp)
```

録音とモデルは大きいので Git に入れていない。次の場所から取って置く。

- ピアノ（Moonlight、833MB）: https://archive.org/download/httpswww.ir.isas.jaxa.jpcyamauchaccuratesalamander/MoonlightSalamanderGrandPianoV6.3_48khz24bit_flac.zip を展開し、`48khz24bit` や `sfz_daw` が `sounds/moonlight` の直下に来るように置く
- 弦（VSCO 2、285MB）: https://github.com/sgossner/VSCO-2-CE の `SFZ` ブランチから、`bowed.py` の `SEATS` にある 7 つの `.sfz` と、それが読む `Strings` の録音を、フォルダの形のまま `sounds/vsco2` に置く
- 演奏 AI のモデル（259MB）: Hugging Face の `yhj137/pianist-transformer-rendering` を `models/pianist` に置く
- 元の Salamander（`--sound salamander` を使うときだけ）: https://freepats.zenvoid.org/Piano/acoustic-grand-piano.html から 44.1kHz・16bit の版を取り、`SalamanderGrandPianoV3Retuned.sfz` が `sounds/salamander` の直下に来るように置く
