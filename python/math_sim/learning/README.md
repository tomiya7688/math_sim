# 計算学習の基礎契約

## 目的

途中式の説明と検証に使う数式と計算トレースを共有する。

## 責務と境界

式の構造と解釈条件を保持し、計算ステップの連続性を確認する。
定数の加算と乗算は厳密有理数で計算してステップを生成する。
式の自由入力の解析、一般的な証明、GUI 表示は未対応。
検証状態は呼び出し側が記録する情報であり、この契約自体が等価性を証明するものではない。

## 構成

expression.py は厳密な数値、変数、加算、乗算、べきと解釈コンテキストを定義する。
trace.py は規則と前提条件を含む計算ステップとその列を定義する。
rules.py は定数演算からステップを生成する。
背景と受入条件は [Issue 330](https://github.com/tomiya7688/math_sim/issues/330) を参照する。

## 実行・テスト

リポジトリルートで `python` を PYTHONPATH に設定し、
`python -m unittest discover -s tests -p "test_learning_*.py"` を実行する。

## 入出力とエラー

式ノードは型と引数の個数を検証する。コンテキストは定義域、仮定、
変換規約、束縛変数を保持する。無効な構造は例外として通知する。
自由入力の実行や外部データの取得は行わない。

指定した子ノード位置 `path` で定数の加算・乗算を一段だけ畳み込める。空の位置は根を表す。元の式と他の枝を保持し、適用位置をステップに記録する。外部検証状態は未検証のままとする。

指定位置の加算から 0、乗算から 1 を除く規則を提供する。残りの順序と他の枝を保持する。
単位元がない場合はエラーとし、0 を含む積の消去は行わない。

二項積で明示された -1 の二重適用を指定位置で除去する。左右どちらの因子位置も許容する。二項積以外への暗黙の展開は行わない。

二項和 `(x+a)+b` の右側にある `a` と `b` が厳密な有理数定数の場合、
指定位置で `x+(a+b)` に局所集約できる。和は厳密に計算し、`x` と他の枝を保持する。
適用位置と変形前後の式を一つのステップに記録し、解釈の仮定を変更しない。
一般の結合則による並べ替えや多項式全体の簡約は行わない。対象構造に一致しない場合はエラーを通知する。

二項積 `(x*a)*b` の右側にある `a` と `b` が厳密な有理数定数の場合、
指定位置で `x*(a*b)` に局所集約できる。積は厳密に計算し、`x` と他の枝を保持する。
適用位置と変形前後の式を一つのステップに記録する。因子の並べ替えや
積全体の簡約は行わない。対象構造に一致しない場合はエラーを通知する。

非ゼロの有理定数を指数 -1 で累乗した式は、指定位置で厳密な逆数に畳み込む。ゼロ、記号の底、他の指数は拒否する。変形前後と位置を記録し、検証状態は未検証とする。

二項積の一方が明示的な -1 の場合、逆数 `(-1*x)^(-1)` の負号を外へ移せる。
指数は厳密な -1 に限定し、対象因子が非ゼロという条件を記録する。
既知のゼロ因子は拒否し、検証状態は条件付きとする。

二重逆数 `(x^(-1))^(-1)` は対象因子が非ゼロという条件付きで指定位置から除去する。既知のゼロと指数が一致しない式は拒否する。

ゼロの減算は二項和 `x + (-1 * 0)` として指定位置で除去できる。
積の二つの定数の順序は問わない。記号を含む積や別の係数は拒否し、
変形前後と位置を記録する。

二項和の左右にある明示的なゼロは `remove_added_zero` で指定位置から除去できる。多項和や積の値推定は対象外で、生成ステップは未検証として記録する。

指数が明示的な厳密定数 1 の累乗は `remove_power_one` で指定位置から除去できる。底と他の枝を保持し、変形は未検証として記録する。

明示的な指数 0 は `remove_power_zero` で 1 に変形できる。底が非ゼロという条件を記録し、明示的なゼロ底は拒否する。複合式の非ゼロ性は自動証明しない。

同一式の減算は二項和 `x + (-1 * x)` として `remove_subtracted_self` で簡約できる。構造を比較し、対象式が定義されていることを条件として記録する。

二項積の左右にある明示的な厳密定数 0 は `remove_multiplied_zero` で 0 に簡約できる。
他因子が定義されていることを条件として記録し、検証状態は条件付きとする。
指定位置と他の枝を保持し、多項積やゼロ因子がちょうど一つでない式は拒否する。ゼロ同士の積は定数演算で処理できる。

二項積の因子とその逆数は `cancel_reciprocal_product` で 1 に簡約できる。
因子の定義と非ゼロを条件として記録し、明示的なゼロ底は拒否する。
構造が一致する両順序を許容し、他の枝を保持する。

明示的な底 1 の累乗は `remove_one_base_power` で 1 に簡約できる。
指数が定義されていることを条件として記録し、条件付きステップとする。

明示的な底 0 と厳密な正の整数指数の累乗は `remove_zero_base_positive_integer_power` で 0 に簡約できる。
指数 0、負数、非整数の有理数、記号式は拒否する。指定位置と他の枝を保持し、
変形前後を未検証のステップとして記録する。

明示的な有理定数を底とし、厳密な整数を指数とする累乗は `fold_integer_power(expression, path=())` で厳密に計算できる。
指数の絶対値は 64 以下とし、結果の分子・分母はそれぞれ 4096 ビット以下に限定する。
0 の 0 乗と 0 を底とする負の指数は拒否する。指定位置の変形前後を一つのステップに記録し、他の枝を保持する。

明示的な有理定数を底とする非整数の有理数乗は `fold_exact_rational_power(expression, path=())` で、結果が厳密な有理数になる場合に限り計算できる。指数の分子の絶対値と分母はそれぞれ 64 以下とする。負の底は指数の分母が奇数の場合に限り許容し、ゼロを底とする負の指数は拒否する。
結果の分子・分母はそれぞれ 4096 ビット以下に限定する。指定位置の変形前後を一つのステップに記録し、他の枝を保持する。検証状態は未検証とする。

二項積の一方だけが和のとき、`distribute_multiplication(expression, path=())` で各項との積へ分配できる。
`(a + b) * c` は `a * c` と `b * c` に、`c * (a + b)` は `c * a` と `c * b` になる。
和の項数は問わず、k 項の和は k 個の積の和になる。項の順序は入力の順序を保つ。
両方の因子が和の場合、和を持たない積、多項積は拒否する。指定位置以外の枝を保持し、
変形は未検証として記録する。

入れ子の和は `combine_like_terms(expression, path=())` で平坦化し、定数以外の部分が同じ項の係数を合計できる。
係数として扱うのは、厳密定数と定数以外の式からなる二因子の積だけである。三因子以上の積は項全体を構造で比較し、
`2 * x * y` と `3 * x * y` は同類項としてまとめない。
係数は左右どちらの因子でもよく、残りの式は構造で比較する。まとめた項は、その組で最初に現れた項の
係数の位置を引き継ぐ。`x * 2 + x * 3 + 4 * x` は `x * 9` になる。
定数だけの項はまとめず、定数計算の規則に任せる。
合計した係数が 0 なら定数 0、1 なら残りの式だけを項にする。
係数が 0 になる相殺では式が消えるため、`相殺した式が定義されている` を条件に記録し、
そのステップを条件付きとする。同類項がない場合や和でない対象は拒否する。
指定位置以外の枝を保持し、相殺しない変形は未検証として記録する。

和の各項に共通する定数因数は `factor_common_constant(expression, path=())` でくくり出せる。
入れ子の和は平坦化し、各項の係数の最大公約数を因数とする。係数が分数のときは分子の最大公約数と
分母の最小公倍数で求める。符号は最初に現れる 0 でない係数へ合わせ、`4 * x + 6` は `2 * (2 * x + 3)`、
`-2 * x + -4` は `-2 * (x + 2)` になる。最大公約数が 1 の場合や和でない対象は拒否し、
指定位置以外の枝を保持して、変形は未検証として記録する。
この規則は `arithmetic.factor_common_constant` として計算プランと課題 `factor` から使える。

## 明示的な計算プラン

`math_sim.learning.plan.execute_plan(expression, requests, context=None)` は
`CalculationTrace` を返す。`RuleRequest(rule_id, path=())` を 1〜64 件指定する。
各要求は直前の変形後の式に適用する。空の `path` は根を表し、各添字は子の位置を表す。

許可する規則 ID は `arithmetic.add_constants`、`arithmetic.multiply_constants`、
`arithmetic.fold_reciprocal`、`arithmetic.extract_reciprocal_sign`、
`arithmetic.remove_double_reciprocal`、`arithmetic.cancel_reciprocal_product`、
`arithmetic.fold_integer_power`、`arithmetic.fold_exact_rational_power`、`arithmetic.remove_added_zero`、`arithmetic.remove_subtracted_zero`、
`arithmetic.remove_power_one`、`arithmetic.remove_one_base_power`、`arithmetic.remove_subtracted_self`、
`arithmetic.distribute_multiplication`、
`arithmetic.combine_like_terms`、
`arithmetic.factor_common_constant`、
`arithmetic.remove_power_zero`、`arithmetic.remove_multiplied_zero`、
`arithmetic.remove_zero_base_positive_integer_power`。
追加で `arithmetic.collect_additive_constants`、`arithmetic.collect_multiplicative_constants`、
`arithmetic.remove_double_negation` を許可する。
`arithmetic.collect_additive_constants` は二項和 `(x+a)+b` の末尾の厳密定数を `a+b` に集約する。
`arithmetic.collect_multiplicative_constants` は二項積 `(x*a)*b` の末尾の厳密定数を `a*b` に集約する。
`arithmetic.remove_double_negation` は二項積の明示的な -1 による二重の符号反転を除く。
各 -1 は左右どちらの因子でもよく、指定位置以外の枝を保持する。
`arithmetic.fold_reciprocal` は非ゼロの厳密定数の逆数を計算する。
`arithmetic.extract_reciprocal_sign` は二項積の明示的な -1 を逆数の外へ移し、
`arithmetic.remove_double_reciprocal` は二重逆数を除く。
`arithmetic.cancel_reciprocal_product` は構造が一致する因子と逆数の積を 1 にする。
後の三規則は対象因子の非ゼロ条件を記録する。積の相殺では因子の定義条件も記録する。
明示的なゼロは拒否し、記号式の非ゼロ性は自動証明せず条件付きとして記録する。
`arithmetic.remove_power_one` は明示的な指数 1 を除去して底を保持する。
`arithmetic.remove_one_base_power` は明示的な底 1 を 1 に簡約し、指数が定義されていることを条件として記録する。
`arithmetic.remove_subtracted_self` は二項和 `x + (-1 * x)` を 0 に簡約する。
積の -1 は左右どちらでもよい。左右の対象式は構造が一致する必要があり、
対象式が定義されていることを条件付きステップに記録する。
`arithmetic.distribute_multiplication` は `distribute_multiplication` を使い、
和を含む二項積を各項との積の和へ展開する。項数は問わず、両方の因子が和の式や
和を持たない積は拒否する。
`arithmetic.factor_common_constant` は `factor_common_constant` を使い、和の共通の定数因数をくくり出す。
`applicable_steps(expression)` は、現在の式に適用できる規則と位置を `RuleRequest` として列挙する。
根から順に子ノードをたどり、各規則を試して成功した組だけを重複なく返す。
走査は 64 ノード、深さ 32、結果は 32 件で打ち切る。式でない入力は TypeError となる。

`shortest_plan(expression, target, max_depth=4, max_states=64)` は、現在の式から目標式へ至る
規則列を幅優先で探す。`max_depth` は経路の長さ、`max_states` は展開する状態の数で、
開始式も1件として数える。上限内で見つからない場合は `None` を返す。これは経路が存在しないことを
意味しない。開始式がすでに目標式と一致する場合は空の列を返す。
同じ規則と位置の要求を繰り返す経路は探索しないため、返す列はこの制約の下での最短になる。
式でない入力は TypeError、上限が正の整数でない場合は ValueError となる。
`arithmetic.combine_like_terms` は `combine_like_terms` を使い、入れ子の和を平坦化して
同類項の係数を合計する。定数だけの項はまとめない。
`arithmetic.remove_power_zero` は明示的な指数 0 を扱い、底の非ゼロ条件を記録する。
`arithmetic.remove_multiplied_zero` は二項積の一方だけが明示的な 0 の場合に、
他因子の定義条件を記録して 0 にする。
`arithmetic.remove_zero_base_positive_integer_power` は明示的な底 0 と
厳密な正整数指数を 0 にする。指数 0、負数、非整数、記号式は拒否する。
`arithmetic.remove_additive_identity` と `arithmetic.remove_multiplicative_identity` は
既存の `remove_identities` を使い、指定位置の和から明示的な 0、積から明示的な 1 を除く。
多項和・多項積では一致する単位元をすべて除き、残る項の順序を保持する。
すべてが単位元なら対応する定数を返し、残りが一つならその式を返す。
単位元がない場合や、要求 ID と対象演算が一致しない場合はエラーとなる。
各規則は指定位置以外の枝を保持する。
規則と対象演算が一致しない場合、不正な位置、未対応の ID や要求数はエラーとなる。
コンテキストはトレースに保持し、各ステップの条件と検証状態を引き継ぐ。
文字列の解析や等価性の自動証明は行わない。

```python
from math_sim.learning.expression import Expr
from math_sim.learning.plan import RuleRequest, execute_plan

expression = Expr.add(Expr.constant(2), Expr.constant(3))
trace = execute_plan(expression, (RuleRequest("arithmetic.add_constants"),))
assert trace.steps[-1].output_expr == Expr.constant(5)
```


`CalculationTrace` は隣接ステップの出力式と次の入力式が構造的に一致することを要求する。
式の数学的な同値性を判定する規則ではなく、順序や構造が異なる式は一致しない。

`plan.validate_trace_replay(trace)` は各ステップの規則を入力式と位置から再実行し、
規則 ID、出力式、前提条件、検証状態を照合する。条件付きの規則を検証済みと書き換えた場合など、
再実行結果との不一致や未対応規則は ValueError となる。64 ステップを超えるトレースも拒否する。
`validate_trace_replay(trace, *, expected_input=None, expected_output=None)` には、
呼出側が保持する期待入力と期待出力を `Expr` として任意に指定できる。
指定した場合は最初の入力式と最後の出力式をそれぞれ構造的に照合する。
期待式の型が不正なら TypeError、式が一致しなければ ValueError となる。
学習課題などで期待式を渡すと、別の式に対するトレースの混入を検出できる。

`expected_context` に `ExpressionContext` を指定すると、定義域、仮定、変換規約、
束縛変数を照合する。省略時は文脈を照合せず、明示的な `None` は文脈がないことを要求する。
型が不正なら TypeError、不一致なら ValueError となる。

条件の真偽や一般的な等価性は証明せず、記録された検証状態は変更しない。

## 学習者の途中式の照合

`math_sim.learning.assessment.assess_trace` は、課題の期待入力・期待出力・解釈条件を
明示して、提出されたトレースを照合する。各ステップを規則で再実行し、入力と文脈を
課題に照合する。出力が期待式と異なる場合は未到達として扱う。
別の規則列でも、再実行でき、課題の両端と文脈が一致すれば照合対象になる。

```python
from math_sim.learning.assessment import assess_trace
from math_sim.learning.expression import Expr
from math_sim.learning.plan import RuleRequest, execute_plan

initial = Expr.add(Expr.constant(2), Expr.constant(3))
trace = execute_plan(initial, (RuleRequest("arithmetic.add_constants"),))
assessment = assess_trace(
    trace, expected_input=initial, expected_output=Expr.constant(5), expected_context=None
)
print(assessment.status)
```

状態は `MATCHED`、`CONDITIONAL`、`UNVERIFIED`、`INVALID`、`INCOMPLETE` を区別する。
再実行または入力・文脈の照合に失敗した場合は `INVALID`、再実行できても出力が
期待式に一致しない場合は `INCOMPLETE` となり、適用済みステップの条件を保持する。
条件付きステップは条件が成立することを
別途確認する必要があり、未検証ステップも含めて一般的な証明として扱わない。
現行規則は VERIFIED を生成しないため、現在 MATCHED には到達しない。
全ステップが検証済みの場合に限り `MATCHED` となる。
引数の型が不正な場合は TypeError を呼び出し側へ通知する。
式の構造が異なる解答の一般的な同値判定や自由入力の解析は行わない。

## アプリケーションからの照合

`math_sim.application.learning_assessment.AssessLearningTraceCommand` は
GUI と CLI が共通に利用できる照合入口を提供する。
`execute` に提出トレースと課題側の期待入力、期待出力、期待文脈を渡す。
文脈がない課題でも `expected_context=None` を明示する。
戻り値は `TraceAssessment` で、状態、未解決条件、説明を含む。
入力型の誤りは TypeError として呼出側に通知する。

```python
from math_sim.application.learning_assessment import AssessLearningTraceCommand
from math_sim.learning.expression import Expr
from math_sim.learning.plan import RuleRequest, execute_plan

initial = Expr.add(Expr.constant(2), Expr.constant(3))
trace = execute_plan(initial, (RuleRequest("arithmetic.add_constants"),))
assessment = AssessLearningTraceCommand().execute(
    trace,
    expected_input=initial,
    expected_output=Expr.constant(5),
    expected_context=None,
)
print(assessment.status)
```

課題の期待式と文脈は提出データから独立して保持する。
画面や CLI は結果の状態と条件を表示し、未検証や条件付きの照合を証明済みと表示しない。


## 学習評価 CLI

`python -m math_sim.learning_assessment_cli` は標準入力の JSON から課題名と
適用規則の列を読み、`LearningTraceCommand` で実行して
共通の学習評価結果を JSON で標準出力へ返す。
例えば次の JSON を標準入力に渡す。

```json
{"exercise":"addition","rules":[{"rule_id":"arithmetic.add_constants","path":[]}]}
```

`rules` を省略すると、その課題の既定の規則列（`LearningTraceCommand.default_requests`）を使う。
例えば `{"exercise":"like_terms"}` だけで三段階の途中式を照合できる。
`rules` に `null` や空配列を明示した場合は、規則列の指定が不正として標準エラーへ理由を返す。

`addition` は 2 + 3 から 5、`power_zero` は x^0 から 1、`distribution` は 2 * (x + 3) から 2 * x + 6、
`like_terms` は 2 * (x + 3) + 4 * x から 6 * x + 6、`factor` は 4 * x + 6 から 2 * (2 * x + 3)、
`reciprocal_cancel` は x * x^-1 から 1、`fraction_distribute` は (1/2) * (x + 4) から (1/2) * x + 2 を目標とする。
`reciprocal_cancel` は底が非ゼロという条件を残すため、照合結果は条件付きになる。
いずれも解釈文脈は `None` で、期待式は課題側の固定値を使う。
`distribution` は `arithmetic.distribute_multiplication` の後に対象位置 `[1]` の
`arithmetic.multiply_constants` を適用すると目標式に到達する二段階の課題である。
`like_terms` は `arithmetic.distribute_multiplication` を位置 `[0]`、`arithmetic.combine_like_terms` を根、
`arithmetic.multiply_constants` を位置 `[1]` へ順に適用する三段階の課題である。
各課題は目標まで解く既定の規則列を持ち、`default_requests(exercise)` で取り出せる。
`path` は現在の式における子ノードの添字列で、空配列は根を指す。
規則は指定順に適用し、対応する規則と適用位置のみを受け付ける。
自由な数式文字列の実行や任意の期待式の指定は行わない。

出力の `status`、`conditions`、`message` には照合状態、未解決条件、説明が入る。
`conditional` は条件の確認が必要で、`unverified` は規則の検証が未完了である。
どちらも証明済みとして表示しない。入力 JSON や規則の指定が不正な場合は
標準エラーへ理由を出力し、非ゼロで終了する。

## 学習トレースの表示

`math_sim.application.learning_trace.LearningTraceCommand` は固定課題に規則列を適用し、
途中式と照合結果をまとめて返す。`exercise_names()` は選択できる課題名を定義順に返す。
`execute(exercise, requests)` は `LearningTraceResult` を返し、`trace` に実行した途中式、
`assessment` に `AssessLearningTraceCommand` と同じ照合結果を保持する。
`default_requests(exercise)` は課題を目標まで解く既定の規則列を返す。
`expected_expressions(exercise)` は開始式と目標式の組を返す。
未知の課題は ValueError、規則列の型が不正な場合は TypeError となる。
課題の期待式は CLI と同じくこのコマンドが保持し、呼出側は指定しない。

GUI の Learning Trace は `python/math_sim/ui/learning_trace_page.py` が担当し、
課題の選択、規則の選択と追加、規則の JSON 配列の入力、実行、前後と先頭への移動、
自動再生と停止を提供する。
課題を選ぶと目標式を表示し、既定の規則列を入力欄へ入れる。
入力欄が空のまま実行した場合も既定の規則列を使う。
規則の追加欄は `math_sim.learning.plan.available_rules()` が返す規則 ID を選択肢にし、
位置は `0, 1` のようなカンマ区切りの添字で指定する。空欄は根を指す。
Add step は選択した規則を規則列の末尾へ足し、Remove last は末尾の規則を除く。
規則列が空になったときは `[]` を書き、実行時に規則数が足りないことを表示する。
位置に整数以外が入っている場合や規則列が JSON として不正な場合は、理由を表示して書き換えない。
Suggest steps は表示中のステップの出力式（未実行なら課題の開始式）に対して
`applicable_steps` を呼び、適用できる規則と位置を押せる行として並べる。
行を押すと、その規則と位置を最後のステップとして規則列へ追加する。
候補がない場合や課題が不明な場合は、候補の代わりに理由を1行で表示する。
規則列を編集すると実行結果と候補行を破棄し、古い候補を押してしまわないようにする。
Solve は `shortest_plan` で課題の開始式から目標式までの規則列を求め、入力欄へ入れる。
上限内で見つからない場合は `No plan was found within the search limits` と表示する。
規則列が JSON として不正な場合は `rules must be a JSON array` と表示する。
自動再生は 1200 ミリ秒ごとに次のステップへ進み、末尾のステップで止まる。
末尾から再生したときは先頭へ戻ってから進み、Stop は予約済みの表示だけを取り消す。
実行や移動の前に自動再生は取り消す。
規則の入力を編集したとき、または課題を変更したときは、自動再生を停止し、
以前の実行結果と表示中のステップを破棄する。課題変更時は新しい目標式と既定の規則列を表示する。
変更後の途中式と照合結果を表示するには、改めて Run exercise を実行する。
表示は 1 ステップずつで、規則 ID、適用位置、変形前後の式、前提条件、検証状態、
説明、照合状態、未解決条件を示す。
式の表記には `math_sim.learning.expression.format_expression` を使う。
定数と記号はそのまま、加算と乗算は子の表記を括弧で囲んで並べ、
累乗は基底と指数を `^` で結ぶ。累乗の基底または指数が累乗のときは括弧を付けて
`(x^2)^3` と `x^(2^3)` を区別し、累乗と乗算の負数・分数の定数にも括弧を付ける。
式でない入力は TypeError となる。走査は反復なので式の深さで再帰上限に達しないが、
出力の長さは式の大きさに比例し、上限は設けない。
画面はファイルへ保存せず、計算も再実行しない。
入力が不正な場合は以前の結果を破棄し、理由を表示する。
