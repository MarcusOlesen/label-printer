# Label Printer

A desktop app for Windows and the Mac that turns rows copied from a Google Sheet into price labels
for a furniture outlet: paste the rows, check them, and get a PDF with two labels on each A4 sheet,
ready to be cut in half.

![Label Printer with pasted rows, the selected row's label, and the layouts](docs/images/label-printer.png)

It is the second half of the shop's work with new items.
[Label Miner](https://github.com/MarcusOlesen/label-miner) reads the labels on photos of the items
and fills the sheet; the shop sets its prices there; Label Printer prints the price labels.

## Download

These always download the [latest release](https://github.com/MarcusOlesen/label-printer/releases/latest):

- **Windows:** [Label-Printer-Setup.exe](https://github.com/MarcusOlesen/label-printer/releases/latest/download/Label-Printer-Setup.exe)
- **Mac** with an Apple chip (M1 or newer): [Label-Printer-Mac.dmg](https://github.com/MarcusOlesen/label-printer/releases/latest/download/Label-Printer-Mac.dmg)

The programs aren't signed with a paid certificate, so Windows and the Mac both warn the first time.
The downloads page and the [manual](docs/Label-Printer-Vejledning.pdf) (in Danish) say what to click.
[CHANGELOG.md](CHANGELOG.md) lists what is new in each version.

## What it does

- **Takes rows straight from Google Sheets.** The sheet's column names and the batch's name are left
  out, and a selection that is too narrow is refused instead of printed wrong. Every cell can be
  corrected in place, and a copied column of prices fills in downwards.
- **Reads prices as people write them:** `1.699 kr`, `~1699`, `8.999 kr (11.999 kr)`, `1234 4321`,
  `OBS: delvis vare (del 1/3)`. The price it read is shown under the text.
- **Shows what is missing.** Rows without a number, a name or a price are marked and not printed.
  The selected row's label is shown as it will be printed.
- **Four layouts.** "Klassisk" looks like the shop's old labels from Word. The others split long
  product names into a title and smaller details.

  ![The four layouts](docs/images/layouts.png)
- **A PDF to cut in half.** Each label fills exactly half an A4 page, and the PDF asks the print
  dialog for "actual size".
- **Also without a window:** `python -m label_printer --paste rows.tsv --out labels.pdf`.

The app and its manual are in Danish, for the shop's staff. Code, comments and docs are in English.

## Project layout

```
src/label_printer/
  model.py      the Label data class and the sheet's columns
  parsing.py    prices, rows and product names
  layouts.py    the four layouts, drawn with ReportLab
  pdf.py        the PDF with two labels per page, and the picture of one label
  settings.py   what the user has chosen
  system.py     what differs between Windows and the Mac (mac.py: its own calls)
  error_log.py  errors, written to a file beside the settings
  web/          the window: app.py (what the page can ask for), server.py, static/ (the page)
  __main__.py   the command line
tests/          pytest
tools/          the check of a built program, and the text of a release
docs/manual/    makes the Danish manual, with screenshots of the real app
packaging/      PyInstaller, the Windows installer, the Mac's disk image, the icons
```

The window is a web page shown by [pywebview](https://pywebview.flowrl.com/), in WebView2 on Windows
and WebKit on the Mac. Its design is shared with Label Miner.

## Getting started

Requires Python 3.10 or newer, on Windows or a Mac.

```powershell
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
pip install -e . --no-deps
python -m label_printer          # start the app
pytest                           # run the tests
ruff check .
ruff format --check .
```

How to release a version, build the manual and build the programs is in [AGENTS.md](AGENTS.md).

## History

The app was built iteratively together with its user; the commit history follows the versions
that were actually used (see [CHANGELOG.md](CHANGELOG.md)). The early versions were a single
script, which was later split into the package above.

## License

[MIT](LICENSE). Third-party licences are listed in [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).
