import json
from datetime import datetime, timezone
from pathlib import Path

OUTPUT_DIR = Path(__file__).resolve().parent.parent / "output"


def save(module: str, target: str, data: dict) -> Path:
    """Guarda un resultado como JSON en output/."""
    now = datetime.now(timezone.utc)
    OUTPUT_DIR.mkdir(mode=0o700, exist_ok=True)
    # also for a folder created before: other accounts must not read the results
    OUTPUT_DIR.chmod(0o700)
    # target stays out of the file name: it may hold characters Windows rejects
    path = OUTPUT_DIR / f"{module}_{now:%Y%m%d_%H%M%S_%f}.json"
    record = {"module": module, "target": target, "date": now.isoformat(), "data": data}
    path.write_text(json.dumps(record, ensure_ascii=False, indent=2), encoding="utf-8")
    return path


def load(module: str) -> list[dict]:
    """Devuelve los resultados guardados de un módulo, del más reciente al más antiguo."""
    records = []
    for path in sorted(OUTPUT_DIR.glob(f"{module}_*.json"), reverse=True):
        try:
            records.append(json.loads(path.read_text(encoding="utf-8")))
        except (OSError, ValueError):
            # one damaged file must not hide the rest of the history
            continue
    return records


def saved_files() -> list[Path]:
    """Devuelve los archivos del historial, sin otros que haya en la carpeta."""
    return [path for module in ("scan", "ip", "email") for path in OUTPUT_DIR.glob(f"{module}_*.json")]
