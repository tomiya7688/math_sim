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

paired_t は同じ対象の第2系列から第1系列を引き、完全なペアで計算する。欠損ペアを除外し、長さ不一致・ゼロ分散を拒否する。差の独立性と正規性を仮定する。p値と信頼区間は未実装。

independent_t は独立2標本の Welch t 統計量と Satterthwaite 自由度を返す。符号は第1標本から第2標本を引いた方向で、効果量はプールした標本標準偏差による Cohen の d とする。各標本に2件以上必要で、両標本の分散がゼロの場合は拒否する。欠損は標本ごとに除外する。p値と信頼区間は未実装。
