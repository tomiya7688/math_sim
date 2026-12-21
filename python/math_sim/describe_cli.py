"""Describe numeric columns supplied as a JSON object on standard input."""

import argparse
import json
import sys
from dataclasses import asdict

from math_sim.application.data_describe import DataDescribeCommand


# {
#   責務: [main: 標準入力の数値列を要約する],
#   処理: [1: 引数と JSON を読む, 2: 要約を実行する, 3: JSON を出力する],
#   引数: [argv: コマンド引数],
#   戻り値: [終了コード]
# }
def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dataset_id")
    parser.add_argument("columns", nargs="+")
    parser.add_argument("--groupby", help="Name of the string grouping column")
    args = parser.parse_args(argv)
    try:
        data = json.load(sys.stdin)
        if not isinstance(data, dict) or any(
            not isinstance(v, list) for v in data.values()
        ):
            raise ValueError("Expected an object of column arrays")
        command = DataDescribeCommand(lambda _: data)
        result = command.execute(args.dataset_id, args.columns, groupby=args.groupby)
        output = json.dumps({k: asdict(v) for k, v in result.items()}, allow_nan=False)
    except (ValueError, TypeError, KeyError, OverflowError) as exc:
        print(str(exc), file=sys.stderr)
        return 1
    print(output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
