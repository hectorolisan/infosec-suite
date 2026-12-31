import main
from decorators import clean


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
