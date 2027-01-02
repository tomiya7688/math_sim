# math_sim コンテキストマップ

作業の入口を選ぶための索引。仕様本文は各リンク先を正本として参照する。

## 共通アーキテクチャと境界

- 第三者依存・商用利用・外部計算連携: [横断ライセンス設計（提案）](../third-party-backend-policy.md)

- GUIとシミュレーションの境界: [GUIアーキテクチャ](../gui_architecture.md)
- PRレビュー受付・承認基準: [レビュー基準](../review-policy.md)、[レビューチェックリスト](../reviewer-checklist.md)、[PRテンプレート](../../.github/PULL_REQUEST_TEMPLATE.md)
- 宣言コメントのキー・配置・CI範囲: [宣言コメント規約](../commenting.md)
- Go / Rustのformatter・linter・error handling: [品質ゲート](../language-quality-gates.md)
- PR前の1コマンド簡易検査: [ローカルチェック手順](local-checks.md)
- Python依存方向・C++ include・CMake target link境界: [Architecture checker](../../tools/architecture/README.md)、[依存ルール](../../.github/dependency-rules.json)
- README必須項目とCI検査: [READMEポリシー](../readme-policy.md)、[READMEゲート](../../tools/architecture/README.md)

- 計算学習の式とトレース: [学習契約](../../python/math_sim/learning/README.md)
- 言語の選択: 下の「言語の選択」と #172

## 言語の選択

言語は統一せず、分野（domain）ごとに適した言語を選ぶ。方針の正本は Issue #172（多言語実行基盤・言語選定）で、
Math DSL の実装言語は #421 の ADR、形式証明は #232（Lean 4/Mathlib）、GUI の親アプリは
#173・#150（Go、現行 Python/Tkinter は置き換え可能な画面接続層 = View adapter）が扱う。

次の表は現時点の既定と候補であり、新しい分野の言語は #172 の選定基準に従って詳細設計レビューで決める。

| 作業の種類 | 現時点の既定・候補 | 根拠 |
| --- | --- | --- |
| GUI の親アプリ・画面 | Go（現行は Python/Tkinter） | #172、#173、#150 |
| 信号処理・数値計算・物理・既存のネイティブ実装 | C++ | #172、`cpp/engines/` |
| 機械学習・前処理・推論・つなぎ処理・試作 | Python | #172、`python/math_sim/engines/` |
| 統計・統計教材 | 未決。R・Rust・C++ を候補とし、#267 の比較結果に従う | #172、#267 |
| 数式 DSL・式変換・検証寄り処理 | 共通コアは Rust 候補、式変換は Haskell が適性、現行は Python | #172、#421 |
| データ読み込み・CSV/JSON 前処理 | Goose 候補 | #172、#227、#228 |
| 形式証明の検証 | Lean 4/Mathlib | #232 |

新規の分野の言語は #172 の選定基準（ライブラリ成熟度、correctness、性能、決定性、FFI/IPC、
配布サイズ、実行環境の同梱コスト、license、まっさらな環境での配布、CI、保守性）で比較し、
詳細設計レビューで決める。P2 の各教材 Issue も「実装言語・ライブラリは詳細設計レビューで決定」とする。
ユーザー環境へ Python・R・Julia・Fortran などの事前インストールを要求しない。
現行の `python/math_sim/learning` は Python の参照実装であり、共通コア（#171）へ移す候補として扱う。

## 変更の種類から探す

| 作業 | 最初に見る場所 | 次に絞って見る場所 |
| --- | --- | --- |
| GUI・画面起動 | `docs/gui_architecture.md`、`python/math_sim/ui/` | 変更対象の画面・起動コードとその設定 |
| エンジン境界・入出力契約 | `docs/gui_architecture.md` | 作業対象に対応する既存の契約・入出力処理を検索し、変更側と呼び出し側を追う |
| カタログ・登録・検索 | `python/math_sim/registry.py` | `python/math_sim/search.py`、関連テスト。共有manifestの実体は検索で特定する |
| ナビゲーション・画面遷移 | `python/math_sim/navigation.py` | 呼び出し元と `tests/test_navigation.py` |
| Python UI・アプリケーション処理 | `python/math_sim/ui/` または `python/math_sim/application/` | 呼び出し先の `runtime/`・`simulations/` と対象サービスのテスト |
| Pythonシミュレーション | `python/math_sim/engines/`・`simulations/` | 関連する `tests/` のみ |
| 学習トレース・途中式の表示 | `python/math_sim/ui/learning_trace_page.py` | `python/math_sim/application/learning_trace.py`、`tests/test_learning_trace_page.py` |
| C++シミュレーション | 対象の `cpp/engines/<name>/` と `cpp/include/math_sim/` | `cpp/tests/`、該当エンジンの `CMakeLists.txt` |
| 信号処理の教材（遮断周波数） | `python/math_sim/ui/cutoff_frequency_page.py`、`cpp/engines/cutoff_frequency/` | `python/math_sim/engines/cutoff_frequency.py`、`python/math_sim/catalog.py`、`tests/test_cutoff_frequency_page.py` |
| Windows配布・CI | `.github/workflows/` | `packaging/`、`tools/package/`、そのworkflowが参照する設定 |

## 読み進める順番

1. 作業に対応するIssueまたは依頼と、この表の入口を読む。
2. 共有契約を変える作業は、実装に入る前にschema・architectureの該当箇所と利用側を特定する。
3. 対象シンボルを `rg -n` で追い、直接関係するコード・チェックだけ読む。言語間の一貫性が受け入れ条件に含まれる場合だけ、対応する別言語側も追う。
4. 正確な確認コマンドはリポジトリ設定と対象の既存チェックから選ぶ。対象外の全体読み込みや、存在を確認していないコマンドを前提にしない。

現行のディレクトリ配置は変化するため、この索引と実ファイルが食い違ったら `rg --files` で確認し、入口リンクだけ更新する。

## 平均差の信頼区間

`python -m math_sim.interval_cli DATASET FIRST SECOND --mode paired` に列配列の JSON を標準入力で渡す。独立標本は `--mode independent` を指定する。GUI の Mean Interval は同じ計算コマンドを使用する。

`application/interval_history.py` の `IntervalHistoryCommand` は保存関数を呼出側から受け取り、成功した計算の条件と結果を記録する。GUI と CLI の既定動作では履歴を保存しない。保存先の権限管理は呼出側が担当する。

CLI の `--include-history` は結果と履歴レコードを JSON に含める。永続化は呼出側が出力を保存することで行う。観測値の配列は履歴に含めない。既定の出力形式は従来どおり。

GUI の Mean Interval では Include history in result を選ぶと、CLI と同じ履歴レコードを結果に表示する。既定は無効で、画面はファイルへ保存しない。

## 比率の信頼区間

math_sim.statistics.proportion_interval.proportion_interval(successes, trials, confidence=0.95) は独立で共通の成功確率を持つベルヌーイ試行に対し、Wilson score 法の両側近似信頼区間を返す。成功数は 0 以上試行数以下、試行数は正の整数、信頼水準は 0 より大きく 1 未満とする。成功数が 0 または試行数と等しい場合も区間を計算する。


## 正確符号検定

`python/math_sim/statistics/sign_test.py` はペアの差の符号から正確二項検定を行う。
入力条件と対立仮説は [統計モジュール](../../python/math_sim/statistics/README.md) を参照する。
検証は `tests/test_sign_test.py` と共通 Python テストランナーを使用する。

## 独立二標本の並べ替え検定

統計上の前提、CLI と計算量の上限は [統計モジュール](../../python/math_sim/statistics/README.md) を参照する。

Holm 補正の GUI・CLI は `DataHolmAdjustmentCommand` を使用する。明示的な履歴取得には `application/holm_history.py` を使用し、永続化は呼出側が管理する。

符号順位検定の GUI は Signed-Rank Test から実行する。対応列の第1列から第2列を引き、欠損ペアを除外する。独立性と差の対称性を確認する。履歴は `application/signed_rank_history.py` の `SignedRankHistoryCommand` に保存関数を渡して取得する。GUI の Include history in result は既定で無効で、履歴を結果に表示し、画面からファイルへ保存しない。JSON CLI は `python -m math_sim.signed_rank_test_cli <dataset_id> <first> <second>` を使い、標準入力に列配列の JSON オブジェクトを渡す。 `--alternative`、`--alpha`、`--include-history` を指定できる。履歴は指定時だけ結果に含める。検証は `tests/test_signed_rank_page.py`、`tests/test_signed_rank_test_cli.py`、`tests/test_signed_rank_acceptance.py` と共通 Python テストランナーを使う。

## 学習トレースの表示

GUI の Learning Trace は固定課題（`addition`、`power_zero`、`distribution`、`like_terms`、`factor`、`reciprocal_cancel`、`fraction_distribute`）へ規則の JSON 配列を適用し、途中式を1ステップずつ表示する。課題を選ぶと `LearningTraceCommand.expected_expressions()` の目標式を表示し、`default_requests()` の既定の規則列を入力欄へ入れ、入力欄が空のまま実行した場合も既定の規則列を使う。実行は `application/learning_trace.py` の `LearningTraceCommand`、照合は `AssessLearningTraceCommand` を使う。JSON CLI の `python -m math_sim.learning_assessment_cli` も同じコマンドを使う。画面は前後移動・先頭へ戻る・自動再生と停止を提供し、規則の追加欄は `math_sim.learning.plan.available_rules()` の規則 ID を選択肢にして位置を `0, 1` の形で指定し、Add step と Remove last で規則列を編集する。Suggest steps は `math_sim.learning.plan.applicable_steps()` で表示中の式に適用できる規則と位置を押せる行として並べ、行を押すと規則列へ追加する。Solve は `math_sim.learning.plan.shortest_plan()` で開始式から目標式までの規則列を求めて入力欄へ入れる。結果をファイルへ保存しない。検証は `tests/test_learning_trace_page.py`、`tests/test_learning_trace_command.py`、`tests/test_learning_assessment_cli.py` と共通 Python テストランナーを使う。
