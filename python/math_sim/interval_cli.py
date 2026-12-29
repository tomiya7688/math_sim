"""Compute a two-column confidence interval from JSON on standard input."""

import argparse
import json
import sys
from dataclasses import asdict

from math_sim.application.data_interval import DataIntervalCommand
from math_sim.application.interval_history import IntervalHistoryCommand


# {
#   責務: [main: 標準入力の二列から信頼区間を出力する],
#   処理: [1: 引数と JSON を読む, 2: 区間を計算する, 3: JSON を出力する],
#   引数: [argv: コマンド引数],
#   戻り値: [終了コード]
# }
def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dataset_id")
    parser.add_argument("first")
    parser.add_argument("second")
    parser.add_argument("--mode", choices=("paired", "independent"), required=True)
    parser.add_argument("--confidence", type=float, default=0.95)
    parser.add_argument(
        "--include-history",
        action="store_true",
        help="Include a history record in the JSON response",
    )
    args = parser.parse_args(argv)
    try:
        data = json.load(sys.stdin)
        if not isinstance(data, dict) or any(
            not isinstance(v, list) for v in data.values()
        ):
            raise ValueError("Expected an object of column arrays")
        command = DataIntervalCommand(lambda _: data)
        records = []
        if args.include_history:
            command = IntervalHistoryCommand(command, records.append)
        result = command.execute(
            args.dataset_id,
            args.first,
            args.second,
            mode=args.mode,
            confidence=args.confidence,
        )
        payload = asdict(result)
        if args.include_history:
            payload = {"result": payload, "history": records[0]}
        output = json.dumps(payload, allow_nan=False)
    except (ValueError, TypeError, KeyError, OverflowError) as exc:
        print(str(exc), file=sys.stderr)
        return 1
    print(output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
