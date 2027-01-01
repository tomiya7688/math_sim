# 第三者依存・外部計算バックエンド設計

目的：学術・教育・商用利用の両立と計算エンジンの交換可能性を確保します。
状態：設計提案（未実装・レビュー待ち）。
最終確認日：2026-12-31。
関連：[#422](https://github.com/tomiya7688/math_sim/issues/422)、#153、#421、#165、#171、#172、#170、#330、[物理バックエンド](physics_backend.md)。

## 目的と制約

本体のライセンス変更は対象外です。#153 のコード Apache-2.0・自作教材 CC BY 4.0 方針と整合させます。現行の権利状態を確認するまで再ライセンス済みとは扱いません。標準機能は外部ツール不要の自己完結型Windows配布を維持します。

OSI準拠OSSは商用利用可能ですが、商用利用と再配布・結合・ネットワーク提供の義務は別です。非商用限定のソース公開ソフトはOSSと区別します。

## 採用基準

| 分類 | 方針 |
| --- | --- |
| MIT、BSD-2/3-Clause、Apache-2.0、ISC、zlib | 優先候補。版・依存・NOTICEを審査 |
| MPL、LGPL | ファイル単位の公開義務、リンク・再リンク等を個別審査 |
| GPL、AGPL | 原則非同梱。結合・ネットワーク利用を個別審査 |
| SSPL、BSL等 | OSSと区別し、原則非同梱・個別審査 |
| 非商用・学術限定、プロプライエタリ | 許諾された外部連携のみ |
| 不明・未審査 | 拒否 |

外部連携はライセンス回避手段ではありません。IPC、CLI、API、ファイル交換でも結合の実態、利用規約、商用許諾、SDKの再配布条件を確認します。ユーザー自身が導入・契約し、無断同梱や自動取得を行いません。

## 構成と実行境界

```mermaid
flowchart TD
    UI[GUI / CLI] --> APP[Application Command / Response]
    DSL[Math DSL] --> IR[型付き Math IR]
    IR --> APP
    APP --> PLAN[実行計画・能力解決]
    PLAN --> POLICY[ライセンス・権限判定]
    POLICY --> N[Native Core]
    POLICY --> O[審査済み同梱 OSS adapter]
    POLICY --> E[外部 adapter]
    E --> X[ユーザー導入済み独立ツール]
```

Domain、AST、IRには製品固有の型を露出させません。既存Application境界を迂回せず、adapterは能力宣言と型付き要求・応答を実装します。外部adapterは明示選択、許可済み実行ファイル、引数配列（shell展開なし）、制限付き環境・作業領域、入力検証、時間・メモリ上限、cancel、終了コード、プロトコル版を扱います。ネットワーク・ファイル転送は別途許可します。

契約案：BackendDescriptor は id、version、protocolVersion、capabilities、licenseRecordId、distributionMode、traceSupport を持ちます。ExecutionRequest は operation、typedInputs、numericConvention、precision、seed、deadline、profile を持ちます。ExecutionResult は status、typedOutputs、diagnostics、provenance、traceAvailability を持ちます。未対応・拒否・timeout・cancel・数値失敗を区別します。

## 実行プロファイル

Commercialを安全側の既定候補とします。Academicでも許諾を確認し、非商用ツールを同梱しません。Commercialでは非商用・未審査依存を拒否します。ビルド、配布、実行の各境界で判定し、DSLからポリシーを緩和できないようにします。autoは許可済み能力から決定的に選択し、選択理由を記録します。指定backendが利用不能なら明示エラーとし、暗黙fallbackを禁止します。

DSL拡張案（#421のEBNFに合わせて実装者が確定します）：

```text
simulation Fourier {
    backend native;
    signal x = [1, 2, 3, 4];
    result y = fft(x);
    verify y against scipy { atol = 1e-10; rtol = 1e-8; }
}
```

上記は未確定構文です。検算は数値規約・shape・単位・NaN/Infを揃え、絶対/相対許容差を演算別に設定します。形式証明と数値検算を区別し、外部エンジンが途中状態を提供しない場合は取得不能と表示します。

## 候補（未採用・版別監査前）

| 用途 | 同梱審査候補 | 外部連携候補 |
| --- | --- | --- |
| 数値・信号処理 | NumPy、SciPy、OpenBLAS、LAPACK | MATLAB、Octave |
| 記号演算 | SymPy | Mathematica、Maxima、SageMath |
| 物理 | Box2D、Jolt | Simulink等 |
| ML | PyTorch、JAX、ONNX Runtime | 利用許諾済みサービス |
| 可視化 | KaTeX、ECharts、Plotly.js、Three.js | 必要に応じ評価 |

## 依存・研究成果物管理

依存台帳に名称、版/commit、取得元、ハッシュ、SPDX式、著作権、ライセンス原文、直接/推移依存、build/test/runtime区分、リンク方式、配布ファイル、NOTICE、許諾範囲、承認者・根拠・期限を記録します。AND/OR/WITHを解釈し、ORで選択した許諾を記録します。例外は期限付きで再審査します。

論文DOI・引用、アルゴリズム出典・特許、データセット、モデル、図表、フォント、教材の利用・再配布条件を別途記録します。論文に基づく独自実装と付属コードの転載を区別します。実験証跡にはDSL/IR版、backend版、数値規約、seed、精度、環境、入力ハッシュを保存します。秘密情報は保存しません。

## CI・検証

- lockfileと実配布物の依存を照合し、SPDX/CycloneDX SBOMとTHIRD_PARTY_NOTICESを生成します。
- 未審査・禁止依存、期限切れ例外、ライセンス変更、非商用素材の商用配布混入を検出してCIを失敗させます。
- SPDX式、推移依存、許可・拒否、外部ツール欠落、権限拒否、timeout/cancel、異常応答、数値比較、clean Windowsでの標準機能をテストします。
- 機能PRではDSL/IR/adapter/依存台帳/テストを同期し、#421の継続拡張ルールに従います。

## 代替案・リスク・未決事項

全機能自作は依存を減らしますが保守負担が増えます。単一外部エンジンへの固定は短期開発を容易にしますが配布・再現性・交換性を損ないます。共通adapter方式を提案しますが、IPCコスト、数値差、能力差、ライセンス審査負担が残ります。

台帳の正本形式、具体的なCIツール、プロトコル、既定プロファイル、例外承認者、現行依存の棚卸し、候補の版別監査は未確定です。重要な判断はADRで記録し、法的判断が必要なケースは専門家確認を経ます。
