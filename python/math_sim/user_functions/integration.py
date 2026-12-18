from __future__ import annotations

from dataclasses import dataclass
from subprocess import SubprocessError

from math_sim.user_functions.approval import ExecutionApproval
from math_sim.user_functions.contracts import FunctionSpec
from math_sim.user_functions.providers import create_provider


@dataclass(frozen=True)
class UserFunctionIntegralResult:
    samples: int
    lower: float
    upper: float
    estimate: float
    standard_error: float
    seed: int | None
    function_name: str
    provider: str


# {
#   責務: [monte_carlo_integrate_user_function: user functionをMonte Carlo法で積分する],
#   処理: [1: 入力とsample数を検証する, 2: approval付きproviderを作る, 3: batch評価して推定値を返す],
#   引数: [spec: 関数仕様, lower: 下限, upper: 上限, samples: 標本数, seed: 乱数seed, batch_size: batch幅, approval: Python/native実行承認],
#   戻り値: [積分推定値・誤差・再現情報],
#   エラー: [入力不正、未承認任意コード、不正な結果では失敗する]
# }
def monte_carlo_integrate_user_function(
    spec: FunctionSpec,
    lower: float,
    upper: float,
    samples: int = 100_000,
    seed: int | None = None,
    *,
    batch_size: int = 4096,
    approval: ExecutionApproval | None = None,
) -> UserFunctionIntegralResult:
    """Integrate any registered 1-D user function using batched Monte Carlo calls."""
    import numpy as np

    spec.validate()
    if samples <= 0:
        raise ValueError("samples must be greater than 0")
    if batch_size <= 0:
        raise ValueError("batch_size must be greater than 0")
    if not lower < upper:
        raise ValueError("lower bound must be less than upper bound")

    provider = create_provider(spec, approval=approval)
    rng = np.random.default_rng(seed)
    xs = rng.uniform(lower, upper, size=samples)
    ys = np.empty(samples, dtype=float)

    for start in range(0, samples, batch_size):
        end = min(start + batch_size, samples)
        rows = [[float(x)] for x in xs[start:end]]
        try:
            values = provider.evaluate_many(
                rows, {"simulation": "monte_carlo_integral"}
            )
        except SubprocessError as exc:
            raise RuntimeError(f"User function process failed: {exc}") from exc
        if len(values) != len(rows):
            raise ValueError("user function returned an unexpected batch length")
        ys[start:end] = np.asarray(values, dtype=float)

    if not np.all(np.isfinite(ys)):
        raise ValueError("user function produced non-finite values")

    width = upper - lower
    estimate = width * float(np.mean(ys))
    stderr = (
        width * float(np.std(ys, ddof=1)) / np.sqrt(samples) if samples > 1 else 0.0
    )
    return UserFunctionIntegralResult(
        samples=samples,
        lower=lower,
        upper=upper,
        estimate=estimate,
        standard_error=stderr,
        seed=seed,
        function_name=spec.name,
        provider=spec.provider,
    )
