# envaudit-cli

Compares a `.env` file against a schema file (usually `.env.example`) and
lists the keys that are missing, empty, or defined twice.

```
python -m envaudit .env .env.example
```

Add `--json` to get a machine readable report instead:

```
python -m envaudit .env .env.example --json
```

Exit codes are 0 for a clean file, 1 when keys are flagged, and 2 when a
file cannot be read.

Tests:

```
python -m unittest discover -s tests
```
