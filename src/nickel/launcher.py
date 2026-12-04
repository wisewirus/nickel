"""Start Nickel from an app launcher or a terminal."""

from __future__ import annotations

import argparse
import os
import subprocess
import sys
from pathlib import Path

from nickel import __version__


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="nickel", description="Open the Nickel Markdown editor.")
    parser.add_argument("path", nargs="?", type=Path, help="document or starting directory")
    parser.add_argument("--wait", action="store_true", help="run in the foreground")
    parser.add_argument("--version", action="version", version=f"Nickel {__version__}")
    options = parser.parse_args(argv)
    paths = [str(options.path.expanduser().absolute())] if options.path is not None else []

    streams = (sys.stdin, sys.stdout, sys.stderr)
    if os.name == "posix" and not options.wait and any(s and s.isatty() for s in streams):
        # A onefile executable must relaunch through its outer bootstrap so the
        # detached instance has its own extracted libraries and assets.
        command = [sys.argv[0]] if "__compiled__" in globals() else [sys.executable, "-m", "nickel"]
        environment = {
            key: value for key, value in os.environ.items()
            if not key.startswith("NUITKA_ONEFILE_")
        }
        try:
            subprocess.Popen(
                [*command, "--wait", *paths],
                stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                start_new_session=True,
                env=environment,
            )
        except OSError as exc:
            parser.exit(1, f"nickel: could not start the editor: {exc}\n")
        return 0

    from nickel.app import main as run_editor

    return run_editor([sys.argv[0], *paths])
