# Nuitka builds on Windows should behave like GUI applications, without a console window.
# nuitka-project-if: {OS} == "Windows":
#    nuitka-project: --windows-console-mode=disable
# Cocoa provides native input. Skip the optional Qt virtual keyboard on macOS.
# nuitka-project-if: {OS} == "Darwin":
#    nuitka-project: --noinclude-qt-plugins=platforminputcontexts

from nickel.launcher import main

raise SystemExit(main())
