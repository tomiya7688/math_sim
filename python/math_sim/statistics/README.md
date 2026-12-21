# 記述統計

## 目的と境界

descriptive.py は数値列をバッチで要約する。入力データの所有権は呼び出し側にあり、
結果に入力配列を公開しない。Dataset の取得や Command の登録は行わない。
仕様は [記述統計の設計](../../../docs/descriptive-statistics.md) を参照。

## 使用例

```python
from math_sim.statistics.descriptive import describe_numeric, quantile

summary = describe_numeric([1, 2, None, 3], sample=True)
median = quantile([1, 2, 3], 0.5)
```

非数値と bool は TypeError、無限大は ValueError。None と NaN は欠損として扱う。

## 検証

`python` を PYTHONPATH に設定し、
`python -m unittest discover -s tests -p test_descriptive_statistics.py` を実行する。
