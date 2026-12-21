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

Entering `DatasetReader(scope)` grants access to the directory opened at
entry. The reader retains its descriptor until exit. Call `reader.open(path)`
inside that context and close each returned stream. The root is opened
component by component without following links, including its ancestors. File
components are opened relative to the retained descriptor with no-follow flags. Parent traversal
and nonregular files are rejected. Windows and other unsupported platforms
fail closed.

The grant follows the opened directory if it is renamed. Hard links,
directory moves and arbitrary worker code require separate OS isolation.
Windows native handle-relative access and writes remain future work.

On platforms with `O_PATH`, directory traversal uses search handles without
requiring directory listing permission. Other supported platforms require
read permission on each directory.
