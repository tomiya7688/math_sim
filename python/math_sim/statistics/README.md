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
