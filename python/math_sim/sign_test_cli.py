"""Compute an exact paired sign test from JSON on standard input."""

import argparse
import json
import sys
from dataclasses import asdict

from math_sim.application.data_sign_test import DataSignTestCommand


# {
#   責務: [main: 標準入力の二列から符号検定を出力する],
#   処理: [1: 引数と JSON を読む, 2: 符号検定を実行する, 3: JSON を出力する],
#   引数: [argv: コマンド引数],
#   戻り値: [終了コード]
# }
def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dataset_id")
    parser.add_argument("first")
    parser.add_argument("second")
    parser.add_argument(
        "--alternative", choices=("two-sided", "greater", "less"), default="two-sided"
    )
    parser.add_argument("--alpha", type=float, default=0.05)
    args = parser.parse_args(argv)
    try:
        data = json.load(sys.stdin)
        if not isinstance(data, dict) or any(
            not isinstance(v, list) for v in data.values()
        ):
            raise ValueError("Expected an object of column arrays")
        result = DataSignTestCommand(lambda _: data).execute(
            args.dataset_id,
            args.first,
            args.second,
            alternative=args.alternative,
            alpha=args.alpha,
        )
        output = json.dumps(asdict(result), allow_nan=False)
    except (ValueError, TypeError, KeyError, OverflowError) as exc:
        print(str(exc), file=sys.stderr)
        return 1
    print(output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
