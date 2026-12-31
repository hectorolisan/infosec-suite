# AGENTS.md

This file provides guidance to coding agents when working with code in this repository.

## Project

Local CLI for port scanning, IP geolocation and email OSINT, with a read-only Flask dashboard. Everything that the user reads (messages, help, dashboard) and the docstrings are in Spanish. Code, comments, README and commits are in English.

## Commands

Use the virtual environment in `.venv`.

- `pip install --require-hashes -r requirements-dev.txt`: install everything
- `python main.py scan|ip|email|ui|clear`: run the tool
- `ruff check .` and `ruff format .`: lint and format
- `pytest`: tests. The one that runs the real Nmap is skipped if it is not installed; CI installs it

CI (`.github/workflows/ci.yml`) runs `pip-audit`, lint, format check and tests on Python 3.10 and 3.13. It also runs every week, to find new vulnerabilities. There is no Dependabot: dependencies are updated by hand.

Direct dependencies are in the `.in` files. The `.txt` files are generated, never edited. After a change in an `.in` file, run in this order:

```bash
uv pip compile requirements.in -o requirements.txt --universal --python-version 3.10 --generate-hashes --exclude-newer "1 day" --custom-compile-command "see AGENTS.md"
uv pip compile requirements-dev.in -o requirements-dev.txt --universal --python-version 3.10 --generate-hashes --exclude-newer "1 day" --custom-compile-command "see AGENTS.md"
```

## Architecture

- **Flow**: `main.py` validates the input, calls one module of `src/`, prints the result and saves it with `storage.save()`. The dashboard only reads those JSON files, so a change in the shape of a result also changes `src/templates/index.html` and must still read the files already saved.
- **Input validation**: targets and usernames reach the command line of Nmap and sherlock. Validate them first (`validate_target`, `validate_username`), pass lists to `subprocess` and never use a shell.
- **External text**: replies, banners and error messages can carry control characters or rich markup. Print them only through `clean()` of `decorators.py`.
- **Nmap**: run directly, by the absolute path from `find_nmap()`, and read from its XML. On Windows, a bare name or `shutil.which` would also search the current directory. `python-nmap` is not used.
- **holehe**: used as a library. Its command updates itself with pip on start, so never call it. The modules based on password recovery stay off.
- **sherlock**: optional, run as a process with the Python of the virtual environment. Version 0.16.2 ignores `--output` with `--csv`: use `--folderoutput`. It runs with a temporary folder as `cwd`, because `python -m` imports from the current directory. If it fails, the result keeps the email data and adds `username_error`.
- **Geolocation**: `PROVIDERS` in `src/ip_locator.py`, in order of preference. Each one needs a function that returns the common fields.
- **Own public IP**: never saved.
- **History**: a new module also goes in `saved_files()` of `src/storage.py`, or `clear` leaves its results behind.
- **Dashboard security**: it listens only on `127.0.0.1` and each start creates a token, which the link exchanges for a cookie; every page needs it, static files included. Debug mode is always off. `TRUSTED_HOSTS` blocks DNS rebinding and the CSP forbids inline scripts and styles. It has no actions, so it needs no CSRF protection: add it before adding any form.
- **Imports inside commands**: each command imports its module when it runs, because holehe and Flask are slow to load.
- **`decorators.py`** is shared with other Python projects. `handle_errors` exits the process, so use it only in `main.py`, never in `src/`.

## Conventions

- Conventional Commits, in English and lowercase, without body.
- Features go in a branch with a pull request; other changes go directly to `main`.
- Every feature includes its tests, without real network access. `tests/conftest.py` sends the results to a temporary folder.
- Colors come from the variables in `src/static/style.css`. `#333b4b` is the primary color; dark mode uses a lighter tone for text.
