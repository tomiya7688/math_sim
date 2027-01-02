# 信号処理の学習シミュレーション

## 目的

信号処理の教材（Issue #340〜#362）を、途中計算と内部状態を1段ずつ確認できる形で提供します。
最初の実装は遮断周波数（#350）です。

## モデル

RC 回路の遮断周波数を3段階で求めます。

```text
tau = R * C
omega_c = 1 / tau
f_c = omega_c / (2 * pi)
```

図や波形の同期は今後の教材で追加します。計算は C++ エンジンが担当し、Python と GUI は
入出力と表示だけを扱います（言語方針は #172）。

## パラメータと再現性

- 入力は抵抗（オーム）と静電容量（ファラド）で、どちらも正の有限値です。
- 乱数を使わないため、同じ入力は常に同じ結果になります。
- 出力の数値は倍精度で、途中計算の3段階も同じ値から作ります。

## 責務と境界

このディレクトリは教材の説明と実装の対応を記録します。計算は `cpp/engines/<name>/`、
Python 側の起動と結果型は `python/math_sim/engines/<name>.py`、画面は
`python/math_sim/ui/<name>_page.py` が担当します。GUI へ計算式を直接書きません。

## 構成

- 遮断周波数: `cpp/engines/cutoff_frequency/`、`cpp/include/math_sim/cutoff_frequency.hpp`、
  `python/math_sim/engines/cutoff_frequency.py`、`python/math_sim/ui/cutoff_frequency_page.py`。
- カタログ登録: `python/math_sim/catalog.py` の `signal_processing` サブカテゴリ。

## 実行・テスト

```text
cmake -S . -B build -DCMAKE_BUILD_TYPE=Release
cmake --build build --config Release
python -m unittest discover -s tests -p test_cutoff_frequency*.py
python -m unittest discover -s tests/e2e -p test_native_engines.py
```

## 入出力とエラー

画面は抵抗と静電容量を受け取り、遮断周波数・時定数・角周波数と3段階の途中計算
（公式・代入・値・単位）を表示します。数値でない入力、0 以下、有限でない入力は理由を表示し、
エンジンの起動失敗も理由を表示します。

## 制約

- 扱うのは1次の RC 回路のみで、高次のフィルタや周波数応答のグラフは未実装です。
- 演習（穴埋め・段階ヒント・誤答診断）と LaTeX/CSV/JSON 出力は今後の追加対象です。
- 計算は倍精度で、誤差の保証や区間評価は行いません。
