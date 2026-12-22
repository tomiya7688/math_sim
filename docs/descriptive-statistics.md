# 記述統計のバッチ計算

`math_sim.statistics.descriptive` は数値列の要約を計算する純粋なバッチ処理を提供する。
Dataset の読み込み、単位の変換、Command/Response、GUI は統合対象。

## 入力と結果

`describe_numeric(values, *, sample=False)` は整数・実数・None の反復可能オブジェクトを受け取り、
`NumericSummary` を返す。None と NaN は欠損として数え、計算から除外する。
bool と非数値は TypeError、無限大は ValueError とする。

- count は全件数、valid_count は有効件数、missing_count は欠損件数、unique_count は有効値の種類数。
- mean、median、minimum、maximum、total は平均、中央値、最小、最大、合計。
- modes は最多頻度の値すべてを昇順で返す。
- variance と stddev は既定で母分散と母標準偏差。sample=True では標本分散と標本標準偏差を使う。
- q1、q3 は 25、75 パーセンタイル、iqr は q3 − q1、mad は中央値からの絶対偏差の中央値。
- 有効値がない場合、数値要約は None、total は 0、modes は空タプル。標本分散と標本標準偏差は有効値が 2 件未満なら None。

`quantile(values, p)` は 0 ≤ p ≤ 1 の分位点を線形補間する。位置は昇順の値の
`(n - 1) * p` とする（type 7）。欠損の扱いは要約と同じ。

## 検証

`python` を PYTHONPATH に設定して
`python -m unittest discover -s tests -p test_descriptive_statistics.py` を実行する。

## カテゴリ集計

`describe_categories(values)` は文字列と None を受け取り、カテゴリごとの件数と割合を
文字列の昇順で返す。割合の分母は None を除いた有効件数とする。
有効値がない場合はカテゴリを空とし、文字列と None 以外は TypeError とする。

## 重み付き平均

`weighted_mean(pairs)` は値と非負の分析重みの組を受け取る。
None または NaN を含む組は欠損として除外する。bool・非数値は TypeError、
無限大・負の重みは ValueError とする。ゼロ重みは有効件数に含め、
全重みがゼロまたは有効組がない場合の平均は None とする。
積和と重み合計を有理数で計算し、最後に浮動小数点へ変換する。

## 結果の出所

`describe_dataset_column(dataset_id, column, values, sample=...)` は数値要約とともに
Dataset ID、列名、分散の方式、有効件数、欠損件数を返す。
呼出側は ID と列の対応を保証する。

## アプリケーションコマンド

`DataDescribeCommand(loader).execute(dataset_id, columns)` は、呼出側が渡す取得関数から
指定列の数値要約を返す。取得関数はアクセス権を確認する責任を持つ。
欠損処理は `omit` に対応する。群指定時は `groupby` に群列名を渡す。
列ごとの GroupedDatasetSummary は dataset_id、column、groupby と groups を持つ。
取得関数は指定数値列と群列を同じ行順で返す責任を持つ。未対応の欠損処理は取得前に拒否する。


## CLI and presentation
Run python -m math_sim.describe_cli DATASET_ID COLUMN [COLUMN ...] with PYTHONPATH=python. Supply a JSON object of numeric arrays on stdin. Invalid input exits with code 1.

Use --groupby COLUMN to request grouped summaries. Input arrays must have matching lengths. Missing group values are excluded. Each result retains the dataset and group column identifiers.

present_summary returns chart points and variance method, valid and missing counts.

## 学校 PC 向け性能計測

リポジトリ直下で `$env:PYTHONPATH="python"; python benchmarks/numeric_summary.py --count 10000`
を実行する。合成数値列のバッチ集計時間と tracemalloc のピーク割当バイト数を JSON で出力する。
計測はトレーサー有効時の値であり、プロセス全体の RAM 使用量は含まない。
学校 PC での評価時は CPU・Python バージョン・件数を合わせて記録する。

入力列は計測開始前に生成する。報告するピークは集計中の追加割当で、入力列のメモリを含まない。

## 群別数値集計

math_sim.statistics.grouped.describe_grouped_numeric(values, groups, *, sample=False) は、
群名の昇順で GroupedNumericSummary のタプルを返す。各要素の group は文字列、
summary は NumericSummary。入力列の長さは一致が必要で、群名は文字列または None とする。
None の群は除外する。除外される行の数値も検証する。数値の None と NaN は欠損として数え、
無限大や非数値は数値要約と同じ規則で拒否する。sample=True は各群の標本分散を指定する。

## 単回帰の検証

`linear_fit(pairs)` は切片を含む最小二乗法を使う。入力は (x, y) の組とする。
None・NaN を含む組は除外し、無限大・bool・非数値は拒否する。
説明変数が一定の場合は係数を定義できず、目的変数が一定の場合は決定係数を定義できない。

手計算の参照例として (1, 1), (2, 3), (3, 3) を使う。
平均は x が 2、y が 7/3、偏差積和は 2、x の偏差平方和は 2。
傾きは 1、切片は 1/3、決定係数は 3/4 となる。
係数が float の表現範囲を超える場合は ValueError とする。
参照値は実装から生成せず、欠損と退化入力も個別に検証する。
