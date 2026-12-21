# Dataset access

## 目的
ローカルデータセットのアクセス境界を検証する。

## 責務と境界
明示されたルートと書込許可を検証する。OS隔離や競合防止は対象外。
詳細は [設計](../../../docs/dataset-path-scope.md) を参照。

## 構成
scope.py はパスの解決と許可範囲の検証を行う。

## 実行・テスト
python を PYTHONPATH に設定し、python -m unittest discover -s tests -p test_dataset_scope.py を実行する。

## 入出力とエラー
DatasetScope はルートと書込許可を受け取る。authorize は許可された絶対パスを返す。範囲外や書込禁止時は PermissionError を送出する。

## 外部共有の承認

export.py は明示承認の有無を検証し、機密情報と少人数集計の警告を返す。
呼び出し側は実際のユーザー操作から承認を取得し、警告を表示する。
この契約自体は送信処理や匿名化を実行しない。

確認は python -m unittest discover -s tests -p test_export_authorization.py を使用する。

## Read-only file handles

Use `with DatasetReader(scope) as reader` to grant access to the directory
opened at entry. Use `with reader.open(path) as stream` to read a regular
file. Directory-relative no-follow access is required. Windows fails closed.
See [design](../../../docs/dataset-path-scope.md). Run
`python -m unittest discover -s tests -p test_dataset_reader.py` with
`python` on PYTHONPATH.
