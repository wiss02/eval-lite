# Contributing

1. Check existing issues and describe the problem, expected behavior and a minimal reproduction.
2. Fork, create a focused branch and add a regression test. Keep existing functionality and the MIT license intact.
3. Run the project checks from the root:

```sh
PYTHONPATH=src python -m unittest discover -s tests -v
```

4. Open a pull request with a summary, test output and limitations. For vulnerabilities follow [SECURITY.md](SECURITY.md), not a public bug report.

Use synthetic fixtures, no credentials, and document any compatibility changes. Maintainer review and CI results are required evidence, not a substitute for testing.
