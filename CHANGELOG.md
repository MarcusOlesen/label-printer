# Changelog

## 5.0 - 2026-12-19
- A new window, with the same look as Label Miner: the rows, the selected row's label, the layouts
  and "Lav PDF" in one place. Light, dark, or as the computer is set.
- A version for the Mac (M1 or newer).
- Pasting leaves out the sheet's column names and the batch's name, and says so when the selection
  doesn't reach "Pris pr stk".
- New rows replace the old ones. "Behold begge" keeps both, and "Fortryd" undoes it.
- A price read from a longer text is shown under the text.
- The choices of layout, one label per piece, and cut line are remembered.
- A new manual, with the four steps of everyday use first.
- The programs are built, checked and published by GitHub, with links that always give the latest.

## 4.3 - 2026-09-25
- Fractions like "del 1/3" are ignored when reading prices, so "OBS: delvis vare (del 1/3)" no
  longer gives a price of 3.
- The code is split into a package (`src/label_printer`), with tests, CI and a documented build.

## 4.2 - 2026-09-25
- A Danish user manual, generated from screenshots of the real app, and a "? Hjælp" button that
  opens it. The installer includes it.

## 4.1 - 2026-09-25
- A space is only a thousands separator in "1 000" / "10 499" style; any other space separates two
  numbers, so "1234 4321" reads like "1234 (4321)".

## 4.0 - 2026-09-24
- Incomplete rows are skipped instead of blocking the whole PDF.
- An empty recommended price is allowed (printed empty).
- Delete/Backspace removes selected rows.
- A colour legend explains the row highlights.
- The cut line is off by default.

## 3.2 - 2026-09-24
- One label per row by default; optionally one label per piece (STK).

## 3.1 - 2026-09-24
- First version shipped with an installer.

## 3.0 - 2026-09-24
- Layout picker with four layouts. "Klassisk" reproduces the old Word labels and stays the default.
- Product names are split on " | " into a bold title and smaller details.

## 2.0 - 2026-09-24
- Spreadsheet-style GUI for pasting and editing rows.

## 1.0 - 2026-09-24
- First working version: prints labels to a PDF, two per A4 page.
