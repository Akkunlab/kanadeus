# 同梱しているほかの人のコード

| フォルダ | 元 | 版 | ライセンス | 変えた所 |
| --- | --- | --- | --- | --- |
| `airwindows/` | [airwindows/airwindows](https://github.com/airwindows/airwindows) の `plugins/LinuxVST/src/Verbity2` | `bddb4fa` | [MIT](airwindows/LICENSE) | `Verbity2` の 3 ファイルは元のまま。`audioeffectx.h` と `shim.cpp` は、VST SDK なしで組み立てるために kanadeus で書いた物 |
| `pianist_transformer/` | [yhj137/PianistTransformer](https://github.com/yhj137/PianistTransformer) | `747df2d` | [Apache-2.0](pianist_transformer/LICENSE) | 使う 5 ファイルだけを置いた。中身は元のまま |

`pianist_transformer/` で使うモデルは、仕上げの学習に非商用の条件が付いたデータ（[ASAP](https://github.com/fosfrancesco/asap-dataset)）を使っている。仕事で使う曲は、条件を確かめるか、`--performer steady` で作る。
