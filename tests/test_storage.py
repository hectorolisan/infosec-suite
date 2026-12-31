from src import storage


def test_load_returns_newest_first_and_only_its_module():
    storage.save("ip", "8.8.8.8", {"city": "A"})
    storage.save("ip", "1.1.1.1", {"city": "Ñ"})
    storage.save("scan", "localhost", {})

    records = storage.load("ip")

    assert [r["target"] for r in records] == ["1.1.1.1", "8.8.8.8"]
    assert records[0]["data"] == {"city": "Ñ"}


def test_load_skips_damaged_files(output_dir):
    storage.save("ip", "8.8.8.8", {})
    (output_dir / "ip_99999999.json").write_text("{", encoding="utf-8")

    assert len(storage.load("ip")) == 1
