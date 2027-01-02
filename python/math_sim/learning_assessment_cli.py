"""Assess a preset learning exercise from a JSON rule submission on stdin."""

import argparse
import json
import sys
from dataclasses import asdict

from math_sim.application.learning_trace import LearningTraceCommand
from math_sim.learning.plan import RuleRequest

_MAX_INPUT = 16384


# {
#   責務: [main: 標準入力の規則列を固定課題に照合する]
#   処理: [1: 入力を検査する, 2: トレースを実行して照合する, 3: 結果を出力する]
#   引数: [argv: コマンド引数]
#   戻り値: [終了コード]
# }
def main(argv=None):
    """Read a bounded submission and print its assessment as JSON."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.parse_args(argv)
    command = LearningTraceCommand()
    try:
        raw = sys.stdin.read(_MAX_INPUT + 1)
        if len(raw) > _MAX_INPUT:
            raise ValueError("Submission is too large")
        data = json.loads(raw)
        if not isinstance(data, dict) or not {"exercise"} <= set(data) <= {
            "exercise",
            "rules",
        }:
            raise ValueError("Expected exercise and rules")
        exercise = data["exercise"]
        if not isinstance(exercise, str) or exercise not in command.exercise_names():
            raise ValueError("Unknown exercise")
        if "rules" not in data:
            # 規則列を省略したときは課題の既定の規則列を使う
            requests = command.default_requests(exercise)
        else:
            rules = data["rules"]
            if not isinstance(rules, list) or not 1 <= len(rules) <= 64:
                raise ValueError("Expected between 1 and 64 rules")
            requests = []
            for rule in rules:
                if not isinstance(rule, dict) or set(rule) != {"rule_id", "path"}:
                    raise ValueError("Expected rule_id and path")
                path = rule["path"]
                if not isinstance(path, list) or len(path) > 64:
                    raise ValueError("Expected a path of at most 64 indices")
                requests.append(RuleRequest(rule["rule_id"], tuple(path)))
            requests = tuple(requests)
        result = command.execute(exercise, requests)
        output = json.dumps(asdict(result.assessment), ensure_ascii=False)
    except (ValueError, TypeError, RecursionError) as exc:
        print(str(exc), file=sys.stderr)
        return 1
    print(output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
