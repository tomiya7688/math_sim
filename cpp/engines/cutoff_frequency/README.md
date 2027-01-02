# Cutoff frequency engine

## 目的

RC 回路の遮断周波数（カットオフ周波数）を、時定数・角周波数・遮断周波数の3段階に分けて計算し、
途中計算と単位を JSON で返すネイティブエンジンです。

## モデル

`R` を抵抗（オーム）、`C` を静電容量（ファラド）として、次の順に計算します。

```text
tau = R * C
omega_c = 1 / tau
f_c = omega_c / (2 * pi)
```

`f_c` が遮断周波数（Hz）です。`omega_c` は角周波数（rad/s）、`tau` は時定数（s）です。

## パラメータと再現性

- `--resistance`: 抵抗（オーム）。既定値は 1000。
- `--capacitance`: 静電容量（ファラド）。既定値は 1e-06。
- 乱数を使わないため、同じ入力は常に同じ出力になります。出力の数値は IEEE 754 の倍精度で計算します。

## 責務と境界

このエンジンは RC 回路の遮断周波数の計算と途中計算の JSON 出力だけを担当します。
波形の表示、フィルタ設計、グラフ描画は扱いません。上位層は標準出力の JSON を読み、
単位と途中計算を表示します。

## 構成

- `cpp/include/math_sim/cutoff_frequency.hpp`: 計算と入力検査（`math_sim::signal::cutoff_frequency`）。
- `cpp/engines/cutoff_frequency/main.cpp`: 引数の解釈と JSON 出力。
- `python/math_sim/engines/cutoff_frequency.py`: Python から起動するアダプタと結果型。

## 実行・テスト

```text
cmake -S . -B build -DCMAKE_BUILD_TYPE=Release
cmake --build build --config Release
./build/engines/cutoff_frequency --resistance 1000 --capacitance 0.000001
```

複数構成のジェネレータ（Visual Studio など）では実行ファイルが `build/engines/Release/` や
`build/engines/Debug/` の下にできます。Python 側の `EngineProcess` はどちらの配置も探します。

- C++ テスト: `ctest --test-dir build --output-on-failure`（`cutoff_frequency_test`）。
- Python テスト: `python -m unittest discover -s tests -p test_cutoff_frequency.py`。
- ネイティブ起動の確認: `python -m unittest discover -s tests/e2e -p test_native_engines.py`。

## 入出力とエラー

出力は1行の JSON です。`simulation`、`resistance`、`capacitance`、`time_constant`、
`angular_cutoff`、`cutoff_hz`、`unit`、`steps` を持ちます。`steps` の各要素は
`id`、`formula`、`substitution`、`value`、`unit` を持ちます。

抵抗または静電容量が数値でない、0 以下、有限でない場合は標準エラーへ理由を出して終了コード 1 を返します。
計算結果が有限で正にならない場合も同じく終了コード 1 を返します。

## 制約

- 扱うのは1次の RC 回路のみです。RLC や高次のフィルタは扱いません。
- 計算は倍精度のみで、誤差の保証や区間評価は行いません。
- 途中計算は固定の3段階で、学習用の説明文や演習は持ちません。
