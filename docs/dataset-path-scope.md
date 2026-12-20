# Dataset path scope

`math_sim.data_access.scope.DatasetScope` resolves paths against an explicitly
selected existing directory. Read access is the default. Callers must request
write authorization for writes. Absolute paths are accepted only inside the
resolved root.

This is a path validation primitive. It does not enforce OS permissions, prevent
filesystem races between validation and opening, or sandbox workers. Integrate
it at file access boundaries and use OS isolation for untrusted workers.

Run `python -m unittest discover -s tests -p test_dataset_scope.py` with `python` on PYTHONPATH.
