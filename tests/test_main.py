import pytest

import main
from decorators import clean
from src import storage


def test_clean_removes_control_characters_and_markup():
    assert clean("a\x1b]0;x\x07b\x9b31m\u202ec\nd") == "a]0;xb31mc\nd"
    assert clean("[red]x[/red]") == r"\[red]x\[/red]"
    assert clean(None) == "None"


def test_error_messages_are_cleaned(capsys):
    @main.handle_errors("Error")
    def fail():
        raise RuntimeError("\x1b[31m[bold]texto[/bold][/cerrado]")

    try:
        fail()
    except SystemExit as e:
        assert e.code == 1
    output = capsys.readouterr().out
    assert "[bold]texto[/bold]" in output
    assert "\x1b" not in output


def test_ui_never_turns_on_the_debugger(monkeypatch):
    options = {}
    monkeypatch.setenv("FLASK_DEBUG", "1")
    monkeypatch.setattr("werkzeug.serving.run_simple", lambda host, *args, **kwargs: options.update(kwargs, host=host))

    main.ui(8000)

    assert options["host"] == "127.0.0.1"
    assert not options["use_debugger"]
    assert not options["use_reloader"]


@pytest.mark.parametrize(("answer", "remaining"), [("s", 0), ("Sí", 0), ("", 3), ("n", 3)])
def test_clear_deletes_only_the_history_and_only_if_confirmed(output_dir, monkeypatch, answer, remaining):
    for module in ("scan", "ip", "email"):
        storage.save(module, "x", {})
    (output_dir / "notas.json").touch()
    monkeypatch.setattr(main.console, "input", lambda _: answer)

    main.clear()

    assert len(storage.saved_files()) == remaining
    assert (output_dir / "notas.json").exists()


def test_clear_does_not_ask_without_history(monkeypatch):
    monkeypatch.setattr(main.console, "input", lambda _: pytest.fail("no debe preguntar"))
    main.clear()
