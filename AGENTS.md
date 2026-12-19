# Working on Label Printer

For anyone changing the code, people and coding agents alike. The [README](README.md) says what the
app does, how to set it up, how to run the tests and what each file is for.

## Language

The app and its manual are in Danish, for the shop's staff. Everything else is in English: code,
comments, commit messages, the README, the changelog and the text on the downloads page. Names of
buttons and settings are quoted as the app shows them, in Danish.

## Releasing a new version

**Pushing a new `__version__` to `main` publishes a public release.** Any other push to `main`
publishes nothing.

1. Change `__version__` in `src/label_printer/__init__.py`.
2. If the windows look or work differently, build the manual again (see below). After step 1, as the
   manual shows the version number.
3. Write the version's entry in `CHANGELOG.md`. It becomes the text on the downloads page, below the
   download instructions in `tools/release_notes.py`. To see the page's text first:
   `python tools/release_notes.py <version>`.
4. Push to `main`. GitHub runs the tests, builds the programs for Windows and the Mac, starts each
   one to see that it shows a label and saves it, and publishes them on the
   [downloads page](https://github.com/MarcusOlesen/label-printer/releases)
   (`.github/workflows/release.yml`).

## The manual

The PDF is kept in git. Building it takes screenshots of the app, so it needs Windows:

```powershell
pip install -r requirements.txt websocket-client
pip install -e . --no-deps
python docs\manual\make_manual.py
```

The README's two pictures are taken at the same time. Copy them over by hand, from
`build/manual-screenshots/`: `readme_window.png` to `docs/images/label-printer.png`, and
`08_layouts.png` to `docs/images/layouts.png`.

`capture.py` and `manual_style.py` are shared with Label Miner's manual: change both places.

## Building the programs by hand

Build on the system the program is for: `packaging\build.ps1` (with
[Inno Setup](https://jrsoftware.org/isinfo.php) installed) or `packaging/build_mac.sh`. Both freeze
the app with PyInstaller. `tools/check_build.py` checks the result. The Windows installer is
per user, needs no admin rights and upgrades in place.
