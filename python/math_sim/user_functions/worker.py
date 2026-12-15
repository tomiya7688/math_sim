from __future__ import annotations

import builtins
import hashlib
import json
import sys
from pathlib import Path


# {
#   責務: [load_approved_python: 承認済みhashと一致するPython source bytesだけを実行namespaceへロードする],
#   処理: [1: sourceを一度だけbytesとして読む, 2: SHA-256を承認値と照合する, 3: 同じbytesをcompileして実行する],
#   引数: [path: 承認対象ファイル, expected_sha256: 承認時のSHA-256],
#   戻り値: [namespace: entrypointを含むmodule相当のnamespace],
#   エラー: [欠落・読取失敗・hash不一致ではPermissionError]
# }
def load_approved_python(path: str, expected_sha256: str) -> dict[str, object]:
    source_path = Path(path).resolve()
    try:
        source = source_path.read_bytes()
    except OSError as exc:
        raise PermissionError("Approved Python file is missing or unreadable") from exc
    digest = hashlib.sha256(source).hexdigest()
    if digest != expected_sha256.lower():
        raise PermissionError("Approved Python file changed before execution")

    namespace: dict[str, object] = {
        "__name__": "<run_path>",
        "__file__": str(source_path),
        "__package__": "",
        "__loader__": None,
        "__spec__": None,
        "__cached__": None,
        "__builtins__": builtins.__dict__,
    }
    code = compile(source, str(source_path), "exec")
    exec(code, namespace, namespace)  # noqa: S102 - exact approved user source is executed here.
    return namespace


# {
#   責務: [main: worker要求を受け取り承認済み関数を評価する],
#   処理: [1: configとrequestを読む, 2: source hashを検証してloadする, 3: entrypointを評価しJSONを返す],
#   引数: [],
#   戻り値: [0:成功, 1:検証または評価失敗],
#   副作用: [標準入力を読み標準出力または標準エラーへ書く]
# }
def main() -> int:
    try:
        config = json.loads(sys.argv[1])
        request = json.loads(sys.stdin.read())
        namespace = load_approved_python(config["path"], config["expected_sha256"])
        function = namespace.get(config.get("entrypoint", "evaluate"))
        if not callable(function):
            raise TypeError("configured entrypoint is not callable")
        context = request.get("context", {})
        if "rows" in request:
            values = [function(row, context) for row in request["rows"]]
            print(json.dumps({"values": values}, ensure_ascii=False))
        else:
            result = function(request.get("values", []), context)
            print(json.dumps({"value": result}, ensure_ascii=False))
        return 0
    except Exception as exc:  # noqa: BLE001 - report exceptions raised by user code.
        print(str(exc), file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
