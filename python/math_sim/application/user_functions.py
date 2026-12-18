from collections.abc import Callable
from dataclasses import replace

from math_sim.user_functions.approval import ExecutionApproval, authorize_user_code
from math_sim.user_functions.contracts import FunctionSpec
from math_sim.user_functions.integration import (
    UserFunctionIntegralResult,
    monte_carlo_integrate_user_function,
)
from math_sim.user_functions.security import SecurityReport, check_function_spec


# {
#   責務: [UserFunctionService: UIからの検査・明示承認・積分を仲介する],
#   フィールド: []
# }
class UserFunctionService:
    # {
    #   責務: [inspect: 実行せずに関数ファイルの検査結果を返す],
    #   処理: [1: 仕様を検証して静的検査を行う],
    #   引数: [spec: 関数仕様],
    #   戻り値: [SecurityReport]
    # }
    def inspect(self, spec: FunctionSpec) -> SecurityReport:
        return check_function_spec(spec)

    # {
    #   責務: [approve: 信頼された画面の確認を通して実行承認を発行する],
    #   処理: [1: 警告確認状態を反映する, 2: 確認関数を通して承認を取得する],
    #   引数: [spec: 関数仕様, warnings_acknowledged: 警告確認状態, confirm: 実行確認関数],
    #   戻り値: [承認後の仕様と実行承認],
    #   エラー: [検査または承認の拒否ではPermissionError]
    # }
    def approve(
        self,
        spec: FunctionSpec,
        *,
        warnings_acknowledged: bool,
        confirm: Callable[[FunctionSpec, SecurityReport], bool],
    ) -> tuple[FunctionSpec, ExecutionApproval]:
        reviewed = replace(spec, allow_security_warnings=warnings_acknowledged)
        return reviewed, authorize_user_code(reviewed, confirm=confirm)

    # {
    #   責務: [integrate: 承認済み関数をMonte Carlo積分する],
    #   処理: [1: 実行承認を渡して積分する],
    #   引数: [spec: 関数仕様, approval: 実行承認, lower: 下限, upper: 上限, samples: 標本数, seed: 乱数seed],
    #   戻り値: [積分結果],
    #   エラー: [未承認または変更されたファイルでは失敗する]
    # }
    def integrate(
        self,
        spec: FunctionSpec,
        approval: ExecutionApproval,
        lower: float,
        upper: float,
        samples: int,
        seed: int | None,
    ) -> UserFunctionIntegralResult:
        return monte_carlo_integrate_user_function(
            spec, lower, upper, samples, seed, approval=approval
        )
