"""Measure numeric summary time and traced Python allocations on synthetic data."""

import argparse
import json
import time
import tracemalloc

from math_sim.statistics import describe_numeric


# {
#   責務: [main: 合成データの処理時間と割当量を測定する],
#   処理: [1: 件数を検証する, 2: 集計を測定して結果を出力する],
#   引数: [なし: CLI引数を使用する],
#   戻り値: [なし]
# }
def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--count", type=int, default=10000)
    args = parser.parse_args()
    if not 1 <= args.count <= 1000000:
        parser.error("--count must be between 1 and 1000000")
    values = [float(i % 101) for i in range(args.count)]
    tracemalloc.start()
    start = time.perf_counter()
    try:
        result = describe_numeric(values)
        elapsed = time.perf_counter() - start
        _, peak = tracemalloc.get_traced_memory()
    finally:
        tracemalloc.stop()
    print(
        json.dumps(
            {"count": result.count, "seconds": elapsed, "peak_traced_bytes": peak}
        )
    )


if __name__ == "__main__":
    main()
