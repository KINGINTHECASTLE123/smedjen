import pytest

from bilkost import __version__
from bilkost.cli import main


def test_version_flag_prints_version(capsys):
    with pytest.raises(SystemExit) as exc:
        main(["--version"])
    assert exc.value.code == 0
    assert capsys.readouterr().out.strip() == f"bilkost {__version__}"


def test_no_args_exits_cleanly(capsys):
    assert main([]) == 0
    assert "usage: bilkost" in capsys.readouterr().out
