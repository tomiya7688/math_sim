# Dataset path scope

`math_sim.data_access.scope.DatasetScope` resolves paths against an explicitly
selected existing directory. Read access is the default. Callers must request
write authorization for writes. Absolute paths are accepted only inside the
resolved root.

This is a path validation primitive. It does not enforce OS permissions, prevent
filesystem races between validation and opening, or sandbox workers. Integrate
it at file access boundaries and use OS isolation for untrusted workers.

Run `python -m unittest discover -s tests -p test_dataset_scope.py` with `python` on PYTHONPATH.

## Read-only directory-relative access

`open_dataset_read` verifies the root directory descriptor against the granted
identity, then traverses each component with no-follow directory opens.
It rejects parent traversal and requires a regular file. The returned stream
must be closed by the caller. Platforms without directory-relative and
no-follow support, including Windows, fail closed.

Directory moves and hard links require a separate threat assessment. This API
does not sandbox arbitrary worker code. Windows native handle-relative access
and platform validation remain future work. Writes are outside this API.
