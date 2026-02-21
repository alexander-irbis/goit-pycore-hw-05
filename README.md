# goit-pycore-hw-05

## Requirements

- Python 3.14+
- Poetry

## Quick start

```bash
poetry install
poetry run pytest
```

## Git hooks (optional, check-only)

This repository ships a **check-only** hooks set under `.githooks/`:

- `pre-commit`: `ruff format --check` + `ruff check`
- `pre-push`: `pytest`

To activate:

```bash
git config --local core.hooksPath .githooks
chmod +x .githooks/pre-commit .githooks/pre-push
```

## Project layout

- `src/goit_pycore_hw_05/` — package code
- `tests/` — tests
