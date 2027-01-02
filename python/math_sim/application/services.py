from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Callable

from math_sim.engines.cutoff_frequency import (
    CutoffFrequencyResult,
    cutoff_frequency,
)
from math_sim.engines.maze import generate_and_solve_maze
from math_sim.engines.mlp import train_logic_gate as train_mlp
from math_sim.engines.monte_carlo import MonteCarloIntegralResult, integrate_expression
from math_sim.engines.perceptron import train_logic_gate as train_perceptron
from math_sim.engines.random_tree import generate_tree
from math_sim.navigation import NavigationModel
from math_sim.application.user_functions import UserFunctionService


class MazeSimulationService:
    def __init__(
        self,
        runner: Callable[..., dict[str, Any]] = generate_and_solve_maze,
    ) -> None:
        self._runner = runner

    def generate(self, **params: Any) -> dict[str, Any]:
        return self._runner(**params)

    def compare_solvers(
        self,
        base: dict[str, Any],
        solvers: dict[str, str],
    ) -> list[tuple[str, dict[str, Any]]]:
        rows: list[tuple[str, dict[str, Any]]] = []
        for label, solver in solvers.items():
            params = dict(base)
            params["solver"] = solver
            rows.append((label, self._runner(**params)))
        return rows

    def compare_generators(
        self,
        *,
        width: int,
        height: int,
        seed: int,
        generators: tuple[str, ...],
        solver: str = "bfs",
    ) -> list[tuple[str, dict[str, Any]]]:
        return [
            (
                generator,
                self._runner(
                    width=width,
                    height=height,
                    seed=seed,
                    generator=generator,
                    solver=solver,
                ),
            )
            for generator in generators
        ]


class MonteCarloService:
    def __init__(
        self,
        runner: Callable[..., MonteCarloIntegralResult] = integrate_expression,
    ) -> None:
        self._runner = runner

    def integrate(
        self,
        expression: str,
        lower: float,
        upper: float,
        samples: int,
        seed: int | None,
    ) -> MonteCarloIntegralResult:
        return self._runner(expression, lower, upper, samples, seed)


class RandomTreeService:
    def __init__(
        self,
        runner: Callable[..., dict[str, Any]] = generate_tree,
    ) -> None:
        self._runner = runner

    def generate(
        self,
        *,
        depth: int,
        seed: int | None,
        branch_angle: float,
        angle_jitter: float,
        length_decay: float,
        length_jitter: float,
    ) -> dict[str, Any]:
        return self._runner(
            depth=depth,
            seed=seed,
            branch_angle=branch_angle,
            angle_jitter=angle_jitter,
            length_decay=length_decay,
            length_jitter=length_jitter,
        )


class PerceptronService:
    def __init__(
        self,
        runner: Callable[..., dict[str, Any]] = train_perceptron,
    ) -> None:
        self._runner = runner

    def train(
        self,
        gate: str,
        learning_rate: float,
        epochs: int,
    ) -> dict[str, Any]:
        return self._runner(
            gate=gate,
            learning_rate=learning_rate,
            epochs=epochs,
        )


class MlpService:
    def __init__(
        self,
        runner: Callable[..., dict[str, Any]] = train_mlp,
    ) -> None:
        self._runner = runner

    def train(
        self,
        gate: str,
        hidden_units: int,
        learning_rate: float,
        epochs: int,
        seed: int,
    ) -> dict[str, Any]:
        return self._runner(
            gate=gate,
            hidden_units=hidden_units,
            learning_rate=learning_rate,
            epochs=epochs,
            seed=seed,
        )


# {
#   責務: [CutoffFrequencyService: 遮断周波数の計算をアプリケーションへ提供する],
#   フィールド: [runner: 計算を行う関数]
# }
class CutoffFrequencyService:
    # {
    #   責務: [__init__: 遮断周波数の計算関数を保持する],
    #   処理: [1: 計算関数を保存する],
    #   引数: [runner: 計算を行う関数],
    #   戻り値: []
    # }
    def __init__(
        self,
        runner: Callable[..., CutoffFrequencyResult] = cutoff_frequency,
    ) -> None:
        self._runner = runner

    # {
    #   責務: [compute: 抵抗と静電容量から遮断周波数を求める],
    #   処理: [1: 計算関数へ値を渡す, 2: 結果を返す],
    #   引数: [resistance: 抵抗（オーム）, capacitance: 静電容量（ファラド）],
    #   戻り値: [遮断周波数の結果]
    # }
    def compute(self, resistance: float, capacitance: float) -> CutoffFrequencyResult:
        return self._runner(resistance, capacitance)


@dataclass(frozen=True)
class ApplicationServices:
    navigation: NavigationModel
    maze: MazeSimulationService
    monte_carlo: MonteCarloService
    random_tree: RandomTreeService
    perceptron: PerceptronService
    mlp: MlpService
    user_functions: UserFunctionService = field(default_factory=UserFunctionService)
    cutoff_frequency: CutoffFrequencyService = field(
        default_factory=CutoffFrequencyService
    )

    @classmethod
    def default(cls) -> "ApplicationServices":
        return cls(
            navigation=NavigationModel(),
            maze=MazeSimulationService(),
            monte_carlo=MonteCarloService(),
            random_tree=RandomTreeService(),
            perceptron=PerceptronService(),
            mlp=MlpService(),
        )
