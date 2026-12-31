# AGENTS.md

This file provides guidance to coding agents when working with code in this repository.

## Project

Local CLI for port scanning, IP geolocation and email OSINT, with a read-only Flask dashboard. Everything that the user reads (messages, help, dashboard) and the docstrings are in Spanish. Code, comments, README and commits are in English.

## Commands

Use the virtual environment in `.venv`.

- `pip install -r requirements-dev.txt`: install everything
- `python main.py scan|ip|email|ui`: run the tool
- `ruff check .` and `ruff format .`: lint and format
- `pytest`: tests. The one that runs the real Nmap is skipped if it is not installed; CI installs it

CI (`.github/workflows/ci.yml`) runs `pip-audit`, lint, format check and tests on Python 3.10 and 3.13. There is no Dependabot: dependencies are pinned and updated by hand.

## Architecture

- **Flow**: `main.py` validates the input, calls one module of `src/`, prints the result and saves it with `storage.save()`. The dashboard only reads those JSON files, so a change in the shape of a result also changes `src/templates/index.html` and must still read the files already saved.
- **Input validation**: targets and usernames reach the command line of Nmap and sherlock. Validate them first (`validate_target`, `validate_username`), pass lists to `subprocess` and never use a shell.
- **Nmap**: run directly and read from its XML. `python-nmap` is not used.
- **holehe**: used as a library. Its command updates itself with pip on start, so never call it. The modules based on password recovery stay off.
- **sherlock**: optional, run as a process with the Python of the virtual environment. Version 0.16.2 ignores `--output` with `--csv`: use `--folderoutput`.
- **Geolocation**: `PROVIDERS` in `src/ip_locator.py`, in order of preference. Each one needs a function that returns the common fields.
- **Own public IP**: never saved.
- **Dashboard security**: it listens only on `127.0.0.1`, `TRUSTED_HOSTS` blocks DNS rebinding and the CSP forbids inline scripts and styles. It has no actions, so it needs no CSRF protection: add it before adding any form.
- **Imports inside commands**: each command imports its module when it runs, because holehe and Flask are slow to load.
- **`decorators.py`** is shared with other Python projects. `handle_errors` exits the process, so use it only in `main.py`, never in `src/`.

## Conventions

- Conventional Commits, in English and lowercase, without body.
- Features go in a branch with a pull request; other changes go directly to `main`.
- Every feature includes its tests, without real network access. `tests/conftest.py` sends the results to a temporary folder.
- Colors come from the variables in `src/static/style.css`. `#333b4b` is the primary color; dark mode uses a lighter tone for text.
