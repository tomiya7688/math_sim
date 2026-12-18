# User Function Security and Trust Boundary

User-defined Python and native C++ functions run as the current operating-system user. They are **not executed inside a security sandbox**. A static report, warning override, child process, or timeout does not reduce those operating-system permissions.

## Trust and approval boundary

`expression` is the safe default for user-authored formulas. It uses the restricted expression parser and does not execute arbitrary Python or native code.

The `python` and `cpp` providers require an `ExecutionApproval` capability passed separately to `create_provider`. A serialized `FunctionSpec`, including `allow_security_warnings=True`, cannot grant execution permission. `save_spec` does not persist an approval, and `load_spec` rejects unknown approval fields. External JSON commands and agent-facing command handlers must never map a JSON boolean or string into this capability.

The trusted application UI must show the provider, canonical file path, SHA-256, full `SecurityReport`, and the fact that code runs with the current user's OS permissions. Only a direct user confirmation in that trusted UI may call `authorize_user_code`; the callback must not be exposed through an agent/JSON command. Approval is bound to:

- provider (`python` or `cpp`)
- canonical file path
- Python entry point
- file SHA-256
- the explicit permission `execute_as_current_user`

The capability is held in memory and is not part of `FunctionSpec` storage. The current main branch has no user-function approval screen or external command route; callers must supply the trusted UI callback. Do not expose arbitrary-code providers from a UI/agent command until that trusted approval surface exists.

The provider rechecks the approval before execution. The Python worker reads the source once, verifies the approved SHA-256, then compiles and executes those exact bytes; a missing or changed file is rejected. The native provider verifies the source bytes and launches a temporary snapshot containing those exact bytes, rejecting a changed or missing source. This closes path replacement between approval and launch for the checked content. The snapshot is not an OS security boundary against a process with the same user permissions.

`allow_security_warnings` only controls whether a user has reviewed static warnings; it never grants code-execution trust. Critical findings remain non-overridable. Native hash pinning and execution approval have separate roles: `expected_sha256` is a declared integrity expectation, while `ExecutionApproval` records the content the user actually authorized.

## Static-analysis decision model

Findings have three levels:

- `info`: informational only
- `warning`: blocked by default; the user must explicitly set `allow_security_warnings=True`
- `critical`: always blocked by the built-in checker

Expression functions are handled by the restricted expression parser and do not execute arbitrary Python code. A warning override does not approve Python/native execution.

## Python checks

The Python checker parses source with `ast` before the worker process is launched.

Default critical findings include:

- process-spawning imports such as `subprocess` and `posix`
- network/system-sensitive imports such as `socket` and `ctypes`
- frame namespace introspection such as `sys._getframe`, `f_globals`, and `f_builtins`
- dynamic code execution through `eval`, `exec`, `compile`, or `__import__`
- selected shell/process/destructive filesystem calls
- dynamic attribute names, calls returned or passed onward from `getattr`, frame namespace access, mutation through `setattr`/`delattr`, namespace lookups (`vars`/`globals`/`locals`), and explicit `__getattribute__`-family calls or overrides
- wildcard imports and calls selected through dynamic mapping/subscription access
- selected dangerous calls hidden by import aliases or object construction, such as `Path(...).unlink()`; calls to unresolved factories or subscription results are blocked when invoked through a local alias

For calls after subscription access, only `mean()`, `sum()`, and `conjugate()` on expressions rooted in the `values` input (or a local alias) are permitted. Other subscription-selected callable or method targets remain critical.

Warnings include:

- imports outside the small numerical/default allowlist
- ordinary file access through `open()` and `pathlib.Path.open()`
- filesystem/system APIs requiring review
- executable module-level statements that run during module loading

This is a heuristic checker, not proof that code is safe. Critical findings cannot be overridden with `allow_security_warnings=True`. The checker does not sandbox Python or native code.
The alias analysis combines import bindings across the file and may conservatively flag ambiguous or shadowed names. Imports that shadow protected built-in call names are blocked. Windows ACL write permissions are not inspected; the native world-writable bit check applies only on platforms with POSIX permission semantics.

## Native executable checks

Native C++ providers are checked for:

- existence and executable form
- executable permission on non-Windows platforms
- world-writable executable files where that permission model is available
- suspicious temporary/download locations
- SHA-256 integrity

Native binaries without `expected_sha256` produce a warning. A warning override only acknowledges that static finding. Execution still requires a separate `ExecutionApproval`, which is bound to the actual SHA-256 observed during explicit user confirmation.

## Runtime limits

Every external provider also has:

- `timeout_seconds`
- `max_request_bytes`
- `max_response_bytes`
- `max_batch_rows`

These limits reduce accidental hangs and excessive IPC payloads. They do not impose an OS-level CPU, memory, filesystem, or network sandbox.

## Example

```python
from math_sim.user_functions import FunctionSpec, check_function_spec, create_provider

spec = FunctionSpec(
    name="custom",
    provider="expression",
    expression="x[0] + 1",
)

report = check_function_spec(spec)
for item in report.findings:
    print(item.severity, item.code, item.message)

    provider = create_provider(spec)
```

Python/native providers require a separate capability issued only after a trusted UI confirmation:

```python
from math_sim.user_functions import authorize_user_code, create_provider

spec = FunctionSpec(name="custom", provider="python", path="my_function.py")
approval = authorize_user_code(
    spec,
    confirm=trusted_ui.confirm_user_function_execution,
)
provider = create_provider(spec, approval=approval)
```

Never implement `trusted_ui.confirm_user_function_execution` as a callback that reads a field from an external JSON/agent command.

For a native function, pin its digest:

```python
spec = FunctionSpec(
    name="native_custom",
    provider="cpp",
    path="functions/native_custom.exe",
    expected_sha256="<64 hex characters>",
)
```

The Monte Carlo page opens a user-function dialog for file inspection, warning acknowledgement, and a separate execution confirmation. The dialog shows the report and the exact provider, path, hash, entry point, and OS permission. Changes to the selection invalidate approval. Critical findings prevent approval. The application service owns approval and integration so the view can be replaced by the Go parent during migration. Never expose its confirmation callback through an external command.

## Future isolation requirements

The current approval grants intentional execution as the current user; it does not make untrusted code safe. Before supporting execution of untrusted code, define and test an OS-enforced boundary for each supported platform: a restricted identity/container, deny-by-default filesystem and network access, no inherited credentials, CPU/memory/process/file limits, child-process-tree termination, and read-only inputs with a controlled output directory. A subprocess, Python AST checker, temporary native snapshot, timeout, or UI confirmation alone does not satisfy this requirement.
