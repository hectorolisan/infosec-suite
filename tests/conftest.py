import pytest

from src import storage


@pytest.fixture(autouse=True)
def output_dir(tmp_path, monkeypatch):
    """Evita que los tests escriban en el historial real."""
    monkeypatch.setattr(storage, "OUTPUT_DIR", tmp_path)
    return tmp_path
