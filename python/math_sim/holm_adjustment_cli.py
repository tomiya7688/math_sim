"""Compute Holm adjustment from named comparisons on standard input."""

import argparse
import json
import sys
from dataclasses import asdict

from math_sim.application.data_holm_adjustment import DataHolmAdjustmentCommand
from math_sim.application.holm_history import HolmHistoryCommand


# {
#   責務: [main: 標準入力の比較族を補正して JSON を出力する],
#   処理: [1: 入力を読む, 2: 補正を実行する, 3: 結果を出力する],
#   引数: [argv: コマンド引数],
#   戻り値: [終了コード]
# }
def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("family_name")
    parser.add_argument("--alpha", type=float, default=0.05)
    parser.add_argument(
        "--include-history",
        action="store_true",
        help="Include a history record in the JSON response",
    )
    args = parser.parse_args(argv)
    try:
        comparisons = json.load(sys.stdin)
        if not isinstance(comparisons, list) or any(
            not isinstance(pair, list) or len(pair) != 2 for pair in comparisons
        ):
            raise ValueError("Expected an array of [name, p-value] pairs")
        command = DataHolmAdjustmentCommand()
        records = []
        if args.include_history:
            command = HolmHistoryCommand(command, records.append)
        result = command.execute(args.family_name, comparisons, alpha=args.alpha)
        payload = asdict(result)
        if args.include_history:
            payload = {"result": payload, "history": records[0]}
        output = json.dumps(payload, allow_nan=False)
    except (ValueError, TypeError, OverflowError) as exc:
        print(str(exc), file=sys.stderr)
        return 1
    print(output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
