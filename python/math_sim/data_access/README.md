# Dataset access

## 目的
ローカルデータセットのアクセス境界を検証する。

## 責務と境界
明示されたルートと書込許可を検証する。OS隔離や競合防止は対象外。
詳細は [設計](../../../docs/dataset-path-scope.md) を参照。

## 構成
- scope.py: パスの解決と許可範囲の検証。

## 実行・テスト
リポジトリルートで python を PYTHONPATH に設定し、
`python -m pytest tests/test_dataset_scope.py` を実行する。

## 入出力とエラー
DatasetScope はディレクトリと書込許可を受け取る。
authorize は許可された絶対パスを返し、範囲外や書込禁止時は
PermissionError を送出する。存在しないルートは解決時に失敗する。
