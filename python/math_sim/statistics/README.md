# 記述統計

## 目的

数値列の記述統計を再利用可能な形式で計算する。

## 責務と境界

descriptive.py は数値列をバッチで要約する。入力データの所有権は呼び出し側にあり、
結果に入力配列を公開しない。Dataset の取得や Command の登録は行わない。
仕様は [記述統計の設計](../../../docs/descriptive-statistics.md) を参照。

## 構成

descriptive.py は NumericSummary、describe_numeric、quantile を提供する。

## 実行・テスト

`python` を PYTHONPATH に設定し、
`python -m unittest discover -s tests -p test_descriptive_statistics.py` を実行する。

## 入出力とエラー

describe_numeric は数値列と sample オプションを受け取り、不変の NumericSummary を返す。
quantile は数値列と 0 から 1 の確率を受け取り、線形補間した分位点を返す。
非数値と bool は TypeError、無限大や範囲外の確率は ValueError。None と NaN は欠損として扱う。
有効値がない場合、分位点は None を返す。

## 使用例

```python
from math_sim.statistics.descriptive import describe_numeric, quantile

summary = describe_numeric([1, 2, None, 3], sample=True)
median = quantile([1, 2, 3], 0.5)
```

## Seed 付き平均 bootstrap

`bootstrap.bootstrap_mean` は明示した整数 seed で復元抽出し、標本平均と percentile 区間を返す。分位点は線形補間を使う。None と NaN は欠損として除外し、無限大は拒否する。有効値がない場合は区間を None とする。独立同分布を仮定するため、時系列の依存構造には適用しない。

`PYTHONPATH=python python -m unittest discover -s tests -p test_bootstrap_statistics.py` で再現性と境界を確認する。計算量は入力件数と再抽出回数の積に比例する。

## 1標本 t 統計量

one_sample_t は標本平均、帰無平均、t統計量、自由度、Cohenのd、欠損件数を返す。標本分散がゼロの場合はエラーとする。独立した観測と正規母集団を仮定する。p値と信頼区間の計算は未実装。

## 対応あり t 統計量

paired_t は同じ対象の第2系列から第1系列を引き、完全なペアで計算する。欠損ペアを除外し、長さ不一致・ゼロ分散を拒否する。差の独立性と正規性を仮定する。

independent_t は独立2標本の Welch t 統計量と Satterthwaite 自由度を返す。符号は第1標本から第2標本を引いた方向で、効果量はプールした標本標準偏差による Cohen の d とする。各標本に2件以上必要で、両標本の分散がゼロの場合は拒否する。欠損は標本ごとに除外する。

## Student t 分布の p 値

`student_t_probability.student_t_p_value` は有限の t 統計量と正の有限自由度から p 値を求める。対立仮説は `two-sided`（既定）、`less`、`greater` を指定する。不完全ベータ関数を用い、収束できない場合は ArithmeticError を返す。p 値は効果の大きさを示さない。極端な裾確率は浮動小数点の範囲でゼロになり得る。

`python -m unittest discover -s tests -p test_student_t_probability.py` で SciPy の固定参照値と境界を検証する。実行時に SciPy は不要。

自由度 1e8 以上では正規分布の裾に自由度の逆数の二次までの補正を加える。切替前後と t=10、20、35 を固定参照値で検証する。t の絶対値が 40 以上かつ自由度 1e8 以上では両側確率が binary64 の最小正数を下回るため 0 を返す。補正は近似であり、全入力に対する相対誤差保証はない。

## 母平均の t 信頼区間

`mean_interval.mean_confidence_interval` は独立な正規標本を仮定し、Student t の両側確率を二分探索して区間を返す。欠損を除外し、2件未満とゼロ分散を拒否する。信頼係数は 0 と 1 の間で指定する。区間は観測の独立性を仮定する。

`python -m unittest discover -s tests -p test_mean_interval.py` で固定参照値と入力境界を確認する。

数値精度を保つため、信頼係数 1e-8 未満は拒否する。

## 平均差の信頼区間

`paired_interval.paired_confidence_interval` は完全なペアの第2系列から第1系列を引き、差の平均に Student t 区間を適用する。差の独立性と正規性を仮定する。長さ不一致、2ペア未満、ゼロ分散を拒否する。

`independent_interval.independent_confidence_interval` は第1標本から第2標本を引いた平均差の Welch 区間を返す。標本間の独立性と各母集団の正規性を仮定し、等分散を仮定しない。各標本に2件以上が必要で、両方の分散がゼロなら拒否する。両関数の信頼係数は 1e-8 以上 1 未満とする。

`PYTHONPATH=python python tools/run_python_unit_tests.py` で両区間の参照値と境界を検証する。

固定 seed の正規標本を用いた被覆率検証は test_mean_interval_coverage.py と test_interval_coverage.py で行う。有限回のシミュレーションによる確認であり、非正規分布での被覆率を保証しない。

## 正確二項検定

`binomial_test.binomial_test` は独立した同一成功確率の Bernoulli 試行を仮定する。
成功数、試行数、帰無確率を指定し、`two-sided`、`less`、`greater` の p 値を返す。
両側では観測結果以下の確率質量を持つ結果を合計する。帰無確率 0 と 1 も扱う。
整数演算の計算量を制限するため試行数は 1～1000 とする。
入力した浮動小数点数の正確な値を使用し、極小の p 値は 0 に丸められる場合がある。
PowerShell で `$env:PYTHONPATH='python'; python -m unittest discover -s tests -p test_binomial_test.py` を実行する。


## 正確符号検定

`sign_test.sign_test` は独立したペアの差を受け取り、ゼロの差を除外して
帰無仮説の正負確率 0.5 に対する正確二項 p 値を計算する。
差の方向は呼出側で統一する。有限の数値を指定し、非ゼロの差は 1～1000 件とする。
対立仮説は `two-sided`（既定）、`less`、`greater` を指定し、有意水準は
`alpha=0.05` が既定となる。全件が同値の場合は検定できない。

`python -m unittest discover -s tests -p test_sign_test.py` を
`python` を PYTHONPATH に設定して実行する。CI は共通 Python テストランナーから実行する。

## 独立二標本の並べ替え検定

`permutation_test.independent_permutation_test` は第1群から第2群を引いた平均差を使う。
帰無仮説では観測値の群ラベルが交換可能であることを仮定する。独立性だけでは交換可能性は保証されない。
両側は平均差の絶対値、片側は指定方向で同値を含む裾を数える。
固定 seed でラベルを無作為に並べ替え、(該当回数 + 1)/(反復数 + 1) を返す。
入力の二進数表現を整数に換算し、裾の比較で丸め誤差を避ける。
合計 2000 件、反復 9999 回、件数と反復数の積 200 万を上限とする。

`python -m math_sim.permutation_test_cli DATASET FIRST SECOND --seed 0 --resamples 999`
に列配列の JSON を標準入力で渡す。各列の欠損数を別々に記録する。
`PYTHONPATH=python` を設定し、共通 Python テストランナーで検証する。

## 正確符号順位検定

`signed_rank_test.signed_rank_test` は独立した対応差が帰無仮説の下でゼロを中心に対称であると仮定する。
ゼロ差を除き、絶対差の同順位には平均順位を付ける。符号割当を動的計画法で数え、
両側では小さい側の裾確率を2倍して1を上限とする。非ゼロ差は最大50件とする。
`DataSignedRankTestCommand` は許可された二列の差を有理数で計算し、欠損ペア数と契約版を記録する。
対応差の対称性とペア間の独立性は利用者が確認する。

## Holm 多重比較補正

`holm.holm_adjustment` は同じ仮説族の名前付き p 値を受け取り、Holm の逐次棄却法で
家族内第1種過誤率を制御する。名前は空白のみでない一意な文字列、p 値は有限の
0～1、有意水準 `alpha` は 0 より大きく 1 未満とする。既定値は 0.05。
比較が空の場合は拒否する。各調整 p 値は昇順の順位に応じた倍率とそれまでの最大値から
求め、1 を上限とする。結果は入力順で返し、調整 p 値が alpha 以下なら棄却する。
仮説族は解析前に定義し、各検定の p 値が帰無仮説下で妥当であることを確認する。
検定間の独立性は必要ない。

`PYTHONPATH=python` を設定し、`python -m math_sim.holm_adjustment_cli FAMILY --alpha 0.05`
に `[["A", 0.01], ["B", 0.04]]` のような JSON 配列を標準入力で渡す。
検証は `tests/test_holm.py` と `tests/test_holm_adjustment_cli.py` を使用し、
共通 Python テストランナーからも実行する。

## Holm 補正の履歴

`HolmHistoryCommand` は呼出側の保存関数に成功した補正結果を渡す。比較族名、手法、契約版、入力順の比較名と p 値、補正値、判定、有意水準を記録する。保存先の管理は呼出側が担当する。

CLI の `--include-history` は結果と履歴を JSON に含める。既定の出力は従来どおり。GUI の Holm 画面でも履歴表示を選択でき、画面はファイルへ保存しない。
