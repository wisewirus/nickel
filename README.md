# Nickel

Nickel is a keyboard-first Markdown writing app for Windows, macOS, and Linux. It
uses Python and PySide6 for a native desktop interface, visually edits Markdown,
supports fast formatting shortcuts and input rules, keeps crash-recovery drafts,
and exports searchable PDFs.

Previously named **WType**, the project is now **Nickel** as of v0.3.0.
Existing documents, preferences, and recovery drafts remain supported. The
`wtype:` identifiers in saved Markdown comments are retained for compatibility.

![Nickel Material 3 Expressive interface in light mode](docs/images/nickel-material-light.png)

[See the dark appearance](docs/images/nickel-material-dark.png).

## Features

- Rich Markdown editing with headings, inline styles, links, lists, quotes, code,
  horizontal rules, and GitHub-flavored Markdown tables.
- Material 3 Expressive interface with tonal surfaces, a navigation rail,
  animated selection indicators, rounded controls, and a spacious writing canvas.
- Grouped formatting tools with theme-aware icons, shortcut tooltips, and
  accessible control names. Open, Save, and Export sit beside the document title.
- Live document outline with nested headings and keyboard navigation. Open it
  from the rail or with **Primary+Shift+O**; choose a heading to jump to it.
- Named paragraph alternatives: try another draft in place, switch versions, and
  undo changes while keeping the surrounding document intact.
- `Ctrl+B`/`Cmd+B` for bold, `Ctrl+I`/`Cmd+I` for italic,
  `Ctrl+1`…`Ctrl+6`/`Cmd+1`…`Cmd+6` for headings, and `Ctrl+T`/`Cmd+T` for a table.
- Markdown input rules such as `## `, `- `, `> `, and triple backticks.
- Safe local-file writes, external-change detection, and recovery drafts.
- Automatic left-to-right/right-to-left paragraph layout for English and
  Persian/Arabic writing.
- Left, center, and right alignment, plus direction controls for paragraphs
  and selected phrases in mixed Persian/English text.
- Direct A4 PDF export with selectable text.
- Distinct, readable typography for all six Markdown heading levels.
- Separate writing and interface text sizes, with a live preview under
  **View → Appearance…** (also available at the bottom of the navigation rail).
- Preview cards for every theme and a live typography sample in Appearance.
- Word-style document zoom from 50–200%, with a status-bar slider, plus/minus
  buttons, and a clickable percentage to return to 100%.
- Bundled Google Sans typography for Latin text and Vazirmatn typography for
  Persian and Arabic across the interface, writing canvas, and PDF export.
- System, Nickel Light/Dark, Tokyo Night, Catppuccin Mocha/Latte, Everforest,
  Nord, Gruvbox Dark/Light, Equilibrium, Solarized Dark/Light, and Adapta themes.
- Adjustable background opacity and optional native blur using Windows Desktop
  Acrylic/DWM or the Wayland `ext-background-effect-v1` protocol supported by Niri.
- Cascadia Mono code typography with subtle, theme-aware translucent gray
  backgrounds for inline code and padded, visually wrapped fenced code blocks.

Opacity and blur are available under **View**. On Windows, Nickel requests Desktop
Acrylic on current Windows 11 versions and uses composition blur as a fallback on
compatible Windows 10 versions. On Wayland, blur works when the compositor advertises
`ext-background-effect-v1`. On unsupported systems the setting is safely ignored.
Lower the background opacity to make the effect visible.

Choose writing text from 9–32 pt and interface text from 9–20 pt in Appearance.
Zoom magnifies the writing area independently of these sizes; Markdown content
and PDF export styling stay the same. Text sizes and zoom are remembered between
sessions. Use **Primary + mouse wheel**, **Primary + +/−**, or **View → Zoom**.
**Primary+Shift+0** restores 100% zoom; **Primary+0** still selects paragraph style.

The **Write** rail button returns to the full writing canvas. **Outline** opens
a side panel showing the document's heading hierarchy; click a heading or use
the arrow keys and Enter to navigate. **Versions** opens paragraph alternatives.
The formatting bar groups alignment and text direction into menus and moves
overflowing tools into **More formatting tools** on smaller windows.

## Alignment and text direction

Left and Right arrow keys move the cursor visually across mixed Persian/English
text. Hold Shift while pressing an arrow to extend the selection in that direction.

Use the toolbar or **Format → Alignment** to align the current paragraph or
selected paragraphs left, center, or right. **Format → Text Direction** and the
direction buttons apply LTR/RTL to a selected word or phrase. With no selection,
they change the paragraph direction. **Automatic Direction** restores automatic
paragraph direction or removes direction from the same selected phrase.

To position an entire table, click any cell and open **Table** in the menu bar
or formatting toolbar. The left, center, and right choices are saved in
Nickel's Markdown metadata and used in PDF export. Use **Format → Alignment**
to align text inside a cell.

Paragraph layout is saved in hidden Nickel Markdown comments; other Markdown
readers may ignore it. Selected phrase direction uses invisible Unicode isolate
characters, which remain in copied text and saved Markdown. PDF export preserves
both alignment and direction.

## Paragraph alternatives

Place the cursor in a paragraph (or select text within it), then choose
**Edit → New Paragraph Alternative**, click the branch icon in the toolbar, or
press **Primary+Alt+N**. Nickel keeps **Original** and selects a copy named
**Version 2** for you to edit. A version can grow into multiple paragraphs.

Click inside a passage with alternatives, then click **Versions** above
the editor. The menu lists every version and marks the current one. Choose any
entry to use it immediately; switching keeps the edits in the version you leave.
Hover an entry to preview its text. The plus, pencil, and trash controls create,
rename, and remove versions. Creating, switching, renaming, and removing versions
support Undo/Redo. Removing the last extra draft turns the remaining version back
into ordinary text.

Close the versions bar with its **×** button or **Esc**. It stays closed while
you write. Reopen it with the branch icon in the toolbar or
**Edit → Paragraph Alternatives** (**Primary+Alt+V**) without creating another draft.
Start alternatives in prose paragraphs or headings; selecting multiple existing
paragraphs, list items, or table cells is not supported.

Normal saves and recovery drafts retain **all versions** in Nickel HTML comments
inside the Markdown file. Other Markdown readers normally hide those comments,
but the inactive text is still present in the file. For sharing only the visible
versions, use **File → Export Current Versions as Markdown…** or **Export as PDF…**.
Keep the Nickel comments intact when editing the saved file in another application.

## Download

Download the archive for your platform from the repository's **Releases** page:

| Platform | Release archive | Run |
|---|---|---|
| Windows (x86-64) | `Nickel-<version>-windows-x86_64.zip` | Extract and open `nickel.exe` |
| macOS (Apple silicon) | `Nickel-<version>-macos-arm64.zip` | Extract and move `Nickel.app` to Applications |
| macOS (Intel) | `Nickel-<version>-macos-x86_64.zip` | Extract and move `Nickel.app` to Applications |
| Debian 12 and Ubuntu 24.04 (64-bit Intel/AMD) | `nickel-editor_<version>_amd64.deb` | Install with `sudo apt install ./nickel-editor_<version>_amd64.deb` |
| Linux (x86-64, portable) | `Nickel-<version>-linux-x86_64.tar.gz` | Extract and run `./nickel` |

The Debian package installs `/usr/bin/nickel-editor`, a desktop launcher, and its
icon. After installing, open **Nickel** from the app menu or run `nickel-editor`.

The downloadable applications are not currently code-signed. Windows and macOS
may therefore show a security confirmation the first time Nickel is opened. Each
release includes `SHA256SUMS.txt` so downloads can be verified.

## Run from source

Python 3.11 or newer is required.

```bash
python -m venv .venv
. .venv/bin/activate             # Windows: .venv\Scripts\activate
python -m pip install -e .
nickel
```

You can also open a file directly:

```bash
nickel notes.md
```

On Linux and macOS, launching from a terminal returns the prompt while Nickel
keeps running. Use `nickel --wait notes.md` to stay in the foreground or
`nickel .` to start a new document with file dialogs pointed at the current directory.

### Arch Linux package

A package recipe is included in `packaging/aur`. After the v1.0.0 tag has been
pushed, build and install it locally:

```bash
cd packaging/aur
makepkg -si
nickel-editor
```

On Arch, use `nickel-editor` so the editor can coexist with the Nickel
configuration language, which installs `/usr/bin/nickel`. The AUR recipe
fetches the versioned Git tag from the GitHub repository.

On Windows, the same setup can be run from PowerShell without activating the
virtual environment:

```powershell
py -3 -m venv .venv
.venv\Scripts\python.exe -m pip install -e .
.venv\Scripts\nickel.exe
```

## Keyboard shortcuts

“Primary” is Ctrl on Windows/Linux and Cmd on macOS.

| Action | Shortcut |
|---|---|
| Bold / Italic | Primary+B / Primary+I |
| Strikethrough | Primary+Shift+X |
| Inline code / Link | Primary+E / Primary+K |
| Paragraph / Heading 1–6 | Primary+0 / Primary+1…6 |
| Table | Primary+T |
| Bullet / numbered list | Primary+Shift+8 / Primary+Shift+7 |
| Blockquote / code block | Primary+Shift+Q / Primary+Shift+C |
| Horizontal rule | Primary+Shift+H |
| Export PDF | Primary+Shift+E |
| New paragraph alternative | Primary+Alt+N |
| Show paragraph alternatives | Primary+Alt+V |
| Document outline | Primary+Shift+O |
| Shortcut reference | Primary+/ |

## Quality checks

```bash
python -m pip install -e '.[dev]'
pytest
ruff check .
mypy
```

For headless Linux test environments, set `QT_QPA_PLATFORM=offscreen`.

## Packaging and releasing

Qt's deployment tool builds the application for the current platform. Use a
fresh virtual environment and install Nickel with `python -m pip install .`
to keep test-only Qt modules out of the build.

```bash
python -c "from pathlib import Path; Path('dist').mkdir(exist_ok=True)"
pyside6-deploy -c pysidedeploy.spec --force
```

Build the Debian package on Debian 12 with
`bash packaging/debian/build.sh dist/nickel.bin dist`. Use a binary built on
Debian 12 for the published package to retain compatibility with Debian 12 and
Ubuntu 24.04.

GitHub Actions builds all supported release archives when a version tag is
pushed. Update the versions in `pyproject.toml` and `src/nickel/__init__.py`,
and add release notes in `packaging/releases/v1.0.0.md`. Commit the release
changes before creating the matching tag:

```bash
git add -A
git commit -m "Release Nickel v1.0.0"
git tag -a v1.0.0 -m "Nickel v1.0.0"
git push --atomic origin main v1.0.0
```

The release can also be started from **Actions → Release → Run workflow** with a
matching tag. The workflow runs the quality checks, builds each native
application on its target operating system, creates checksums, and publishes the
GitHub Release automatically.

## License

Copyright © 2026 Nickel contributors.

Nickel is free software distributed under the GNU General Public License,
version 3 only. See [LICENSE](LICENSE) for the full terms.

The bundled Google Sans font is copyright © 2025 The Google Sans Project Authors and is
distributed under the SIL Open Font License 1.1. See
`src/nickel/assets/OFL-GoogleSans.txt` in the source tree or `GOOGLE-SANS-LICENSE.txt` in
a release archive for its terms.

The bundled Vazirmatn font is copyright © 2015 The Vazirmatn Project Authors
and is distributed under the SIL Open Font License 1.1. See
`src/nickel/assets/OFL-Vazirmatn.txt` in the source tree or
`VAZIRMATN-LICENSE.txt` in a release archive for its terms.

The bundled Cascadia Mono font is copyright © Microsoft Corporation and is
distributed under the SIL Open Font License 1.1. See
`src/nickel/assets/OFL-Cascadia.txt` in the source tree or
`CASCADIA-MONO-LICENSE.txt` in a release archive for its terms.
