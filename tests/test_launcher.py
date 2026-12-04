import os
import subprocess
import sys
from unittest.mock import Mock

import pytest

from nickel import app, launcher


@pytest.mark.skipif(os.name != "posix", reason="POSIX terminal detachment")
def test_terminal_launch_detaches_from_the_shell(monkeypatch, tmp_path):
    child = Mock()
    monkeypatch.setattr(launcher.subprocess, "Popen", child)
    monkeypatch.setattr(launcher.sys, "stdin", Mock(isatty=lambda: True))
    path = tmp_path / "notes with spaces.md"

    assert launcher.main([str(path)]) == 0
    command, = child.call_args.args
    assert command == [sys.executable, "-m", "nickel", "--wait", str(path)]
    assert child.call_args.kwargs["start_new_session"]
    assert child.call_args.kwargs["stdin"] == subprocess.DEVNULL


def test_wait_opens_the_editor_in_the_current_process(monkeypatch, tmp_path):
    run_editor = Mock(return_value=0)
    monkeypatch.setattr(app, "main", run_editor)
    monkeypatch.setattr(launcher.sys, "stdin", Mock(isatty=lambda: True))

    assert launcher.main(["--wait", str(tmp_path)]) == 0
    run_editor.assert_called_once_with([sys.argv[0], str(tmp_path)])
