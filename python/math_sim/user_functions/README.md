# User Function Providers

## Purpose

This package evaluates numeric functions supplied as restricted expressions, Python source files, or native executables. Python and native providers require a separate, explicit execution approval.

## Responsibilities and boundaries

The package validates function specifications, performs static preflight checks, enforces request/response limits, and launches external workers. The `expression` provider uses a restricted parser. Python and native code run with the current operating-system user's permissions and are not sandboxed.

A `FunctionSpec` or JSON field cannot grant execution permission. A trusted application UI must show the provider, canonical path, Python entry point, SHA-256, security report, and current-user permission before calling `authorize_user_code`. Never expose that confirmation callback through an agent or external JSON command. The current application has no user-function approval screen; do not expose Python/native execution from an app command until the trusted approval surface is connected.

## Structure

- `contracts.py`: serializable specifications and request/response values.
- `approval.py`: in-memory capability bound to provider, canonical path, file SHA-256, and `execute_as_current_user` permission.
- `expression.py`: restricted expression parser.
- `security.py`: static preflight findings and native integrity checks.
- `providers.py`: expression evaluation and approved worker launching.
- `worker.py`: reads Python source once, verifies its approved hash, then compiles and executes those exact bytes.
- [Detailed security and trust boundary](../../../docs/user-function-security.md).

## Build and test

The package is included in the Python application source. From the repository root, run the focused tests with `python -m pytest tests/test_user_function_approval.py tests/test_user_function_security.py`.

## Inputs, outputs, and errors

`FunctionSpec` describes the provider, source, entry point, and resource limits. `create_provider` returns an evaluator that accepts numeric inputs and produces numeric results. Missing or mismatched approval, changed or missing source files, critical static findings, invalid JSON, timeout, non-zero worker exit, or response-limit violations fail closed with an exception. The API does not apply OS-level CPU, memory, filesystem, or network isolation.
