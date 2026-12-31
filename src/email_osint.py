import csv
import re
import subprocess
import sys
import tempfile
from argparse import Namespace
from importlib.util import find_spec
from pathlib import Path

TIMEOUT = 10
SHERLOCK_TIMEOUT = 600
USERNAME = re.compile(r"[A-Za-z0-9_][A-Za-z0-9_.-]{0,63}")


def validate_email(email: str) -> str:
    """Acepta solo un correo con formato válido."""
    from holehe.core import is_email

    if not is_email(email):
        raise ValueError("El correo no es válido")
    return email


def validate_username(username: str) -> str:
    """Acepta solo caracteres habituales: el valor llega a la línea de comandos de sherlock."""
    if not USERNAME.fullmatch(username):
        raise ValueError("El nombre de usuario no es válido")
    return username


def summarize(results: list[dict]) -> dict:
    """Separa los servicios con cuenta de los que no han dado una respuesta fiable."""
    failed = [r for r in results if r["rateLimit"] or r.get("error")]
    return {
        "checked": len(results),
        "found": sorted({r["domain"] for r in results if r["exists"] and r not in failed}),
        "inconclusive": sorted({r["domain"] for r in failed}),
    }


def check_email(email: str) -> dict:
    """Comprueba con holehe en qué servicios está registrado un correo."""
    # slow imports, only needed here. The holehe command is avoided: it updates itself with pip on start
    import httpx
    import trio
    from holehe.core import get_functions, import_submodules, launch_module

    # the modules based on password recovery can alert the owner of the account
    modules = get_functions(import_submodules("holehe.modules"), Namespace(nopasswordrecovery=True))
    results: list[dict] = []

    async def run() -> None:
        async with httpx.AsyncClient(timeout=TIMEOUT) as client, trio.open_nursery() as nursery:
            for module in modules:
                nursery.start_soon(launch_module, module, email, client, results)

    trio.run(run)
    return summarize(results)


def parse_sherlock(report: Path) -> list[dict]:
    """Extrae los perfiles encontrados del CSV de sherlock."""
    with report.open(encoding="utf-8", newline="") as file:
        return [
            {"site": row["name"], "url": row["url_user"]}
            for row in csv.DictReader(file)
            if row["exists"] == "Claimed" and row["url_user"].startswith(("https://", "http://"))
        ]


def find_username(username: str) -> list[dict]:
    """Busca con sherlock los perfiles públicos de un nombre de usuario."""
    with tempfile.TemporaryDirectory() as folder:
        # with --csv, sherlock 0.16.2 ignores --output
        report = Path(folder) / f"{username}.csv"
        command = [sys.executable, "-m", "sherlock_project", "--csv", "--folderoutput", folder, "--no-color"]
        try:
            result = subprocess.run(
                [*command, "--timeout", str(TIMEOUT), username],
                capture_output=True,
                encoding="utf-8",
                errors="replace",
                timeout=SHERLOCK_TIMEOUT,
                # -m imports from the current directory: a private one, not the user's
                cwd=folder,
            )
        except subprocess.TimeoutExpired as e:
            raise RuntimeError("sherlock ha superado el tiempo máximo") from e
        if not report.exists():
            raise RuntimeError(result.stderr.strip()[-300:] or "sherlock ha fallado")
        return parse_sherlock(report)


def investigate(email: str, username: str | None = None) -> dict:
    """Reúne los hallazgos de un correo y, si se indica, de un nombre de usuario."""
    # before the email check, which takes a while
    if username and not find_spec("sherlock_project"):
        raise RuntimeError("--username necesita sherlock: pip install sherlock-project==0.16.2")
    data = check_email(email)
    if username:
        data |= {"username": username, "profiles": []}
        try:
            data["profiles"] = find_username(username)
        except (RuntimeError, OSError) as e:
            # one slow site must not discard the email results
            data["username_error"] = str(e)
    return data
