"""The window, and the bridge between the page and the labels.

The page keeps the rows, as they are in the sheet, and calls ``Api``'s methods
(window.pywebview.api in static/bridge.js). It holds no rules of its own: what
is missing in a row, and what its label looks like, is answered here.
"""

import base64
import functools
import io
import json
import sys
import threading
import time
from datetime import date
from pathlib import Path

import webview

from .. import __version__
from ..error_log import log_error, log_uncaught_errors
from ..layouts import LAYOUTS
from ..model import COL_NAVN, COL_PRIS, COL_STK, COL_VARENR, COL_VEJL
from ..parsing import expand, format_dkk, parse_rows, read_rows
from ..pdf import build_pdf, render_label_image
from ..settings import is_allowed, load_settings, save_settings
from ..system import IS_MAC, clipboard_text, is_dark, open_file, show_appearance, show_in_folder, work_area
from .server import Server

# The window before the page is drawn: the page's own background (see
# static/app.css), so it doesn't flash white
BACKGROUND = {"dark": "#131516", "light": "#e4e7ea"}
SIZE, SMALLEST = (1200, 800), (960, 640)
PACKAGE = Path(__file__).parent.parent
ICON = PACKAGE / "assets" / "label_printer.ico"
MANUAL_NAME = "Label-Printer-Vejledning.pdf"
# Twice the size they are shown in, for sharp screens
PREVIEW_WIDTH, THUMBNAIL_WIDTH = 800, 190


class UserError(Exception):
    """Something the user can put right."""

    def __init__(self, title: str, message: str):
        super().__init__(message)
        self.title = title


def answered(method):
    """Give the page an answer in any case: {"error": {title, message}} when
    the method couldn't do it, with a text for the user."""

    @functools.wraps(method)
    def call(self, *args):
        try:
            return method(self, *args)
        except UserError as error:
            return {"error": {"title": error.title, "message": str(error)}}
        except Exception as error:
            log_error(f"The window asked for {method.__name__}", error)
            return {"error": {"title": "Det gik galt", "message": str(error) or type(error).__name__}}

    return call


class Api:
    """What the page can ask for. Public methods only: pywebview gives the page
    everything that doesn't start with an underscore."""

    def __init__(self):
        self._window = None
        self._settings = load_settings()
        self._server = Server(self._theme)
        self._folder = ""
        self._pdf: Path | None = None
        self._drawing = threading.Lock()  # pdfium does one thing at a time

    @answered
    def hello(self) -> dict:
        return {
            "version": __version__,
            "mac": IS_MAC,
            "settings": self._settings,
            "layouts": [{"key": key, "name": name} for key, (name, _) in LAYOUTS.items()],
            "columns": {
                "varenr": COL_VARENR,
                "navn": COL_NAVN,
                "stk": COL_STK,
                "vejl": COL_VEJL,
                "pris": COL_PRIS,
            },
        }

    # ---- The rows -----------------------------------------------------------

    @answered
    def paste(self) -> dict:
        return self._read(clipboard_text())

    @answered
    def read(self, text: str) -> dict:
        return self._read(text)

    @staticmethod
    def _read(text: str) -> dict:
        pasted = read_rows(text)
        if not pasted.rows:
            raise UserError("Der er ingen rækker at sætte ind", "Kopiér rækkerne i Google Sheets først.")
        if pasted.too_narrow:
            raise UserError(
                "Der mangler kolonner",
                "Markér rækkerne fra kolonne A til og med »Pris pr stk«, og kopiér dem igen.",
            )
        return {"rows": pasted.rows, "headings": pasted.headings}

    @answered
    def check(self, rows: list) -> dict:
        per_stk = self._settings["per_stk"]
        labels = parse_rows(rows, per_stk)
        count = len(expand(labels, per_stk))
        return {
            "labels": count,
            "pages": (count + 1) // 2,
            "rows": {
                str(label.line - 1): {
                    "missing": label.bad_cols,
                    "empty": label.warn_cols,
                    "vejl": format_dkk(label.vejl),
                    "pris": format_dkk(label.pris),
                }
                for label in labels
            },
        }

    @answered
    def preview(self, row: list) -> dict:
        """The row's label in the chosen layout, and small in each of them."""
        labels = parse_rows([row])
        if not labels:
            return {"label": None, "layouts": {}}

        def picture(width, layout):
            buffer = io.BytesIO()
            render_label_image(labels[0], width, layout).save(buffer, "PNG")
            return "data:image/png;base64," + base64.b64encode(buffer.getvalue()).decode()

        with self._drawing:
            return {
                "label": picture(PREVIEW_WIDTH, self._settings["default_layout"]),
                "layouts": {layout: picture(THUMBNAIL_WIDTH, layout) for layout in LAYOUTS},
            }

    # ---- The PDF ------------------------------------------------------------

    @answered
    def make_pdf(self, rows: list) -> dict:
        chosen = self._window.create_file_dialog(
            webview.FileDialog.SAVE,
            directory=self._folder,
            save_filename=f"labels_{date.today():%Y-%m-%d}.pdf",
            file_types=("PDF (*.pdf)",),
        )
        if not chosen:
            return {"pdf": None}
        path = Path(chosen if isinstance(chosen, str) else chosen[0])
        self._save(rows, path)
        open_file(path)
        return {"pdf": {"name": path.name, "folder": str(path.parent)}}

    def _save(self, rows: list, path: Path) -> None:
        settings = self._settings
        labels = parse_rows(rows, settings["per_stk"])
        try:
            with self._drawing:
                build_pdf(labels, path, settings["default_layout"], settings["per_stk"], settings["cut_line"])
        except PermissionError:
            raise UserError(
                "PDF'en kunne ikke gemmes",
                f"{path.name} er nok åben i et andet program. Luk den, og prøv igen.",
            ) from None
        self._pdf, self._folder = path, str(path.parent)

    @answered
    def open_pdf(self) -> dict:
        self._open(open_file)
        return {}

    @answered
    def show_pdf(self) -> dict:
        self._open(show_in_folder)
        return {}

    def _open(self, how) -> None:
        if self._pdf is None or not self._pdf.exists():
            raise UserError("PDF'en findes ikke længere", "Den er flyttet eller slettet. Lav den igen.")
        how(self._pdf)

    # ---- Settings -----------------------------------------------------------

    @answered
    def change_setting(self, key: str, value) -> dict:
        if not is_allowed(key, value):
            raise ValueError(f"{key} can't be {value!r}")
        self._settings[key] = value
        save_settings(self._settings)
        if key == "appearance":
            show_appearance(self._window, value)
        return self._settings

    # ---- The rest -----------------------------------------------------------

    @answered
    def open_manual(self) -> dict:
        open_file(manual_path())
        return {}

    @answered
    def report(self, text: str) -> dict:
        """An error in the page itself, for the log."""
        log_error(f"The page: {str(text)[:2000]}")
        return {}

    def _send(self, command: str) -> None:
        self._window.run_js(f"window.labelPrinter?.command({json.dumps(command)})")

    def _theme(self) -> str:
        appearance = self._settings["appearance"]
        return ("dark" if is_dark() else "light") if appearance == "system" else appearance

    def _on_loaded(self) -> None:
        if self._settings["appearance"] != "system":
            show_appearance(self._window, self._settings["appearance"])


def fitted(size: tuple[int, int], area: tuple[int, int] | None) -> tuple[int, int]:
    """As large as ``size``, but no larger than the screen has room for: the
    button is at the bottom of the window."""
    return (min(size[0], area[0]), min(size[1], area[1])) if area else size


def manual_path() -> Path:
    """In the built program it is in the bundle; otherwise in docs."""
    bundle = getattr(sys, "_MEIPASS", None)
    return (Path(bundle) if bundle else PACKAGE.parents[1] / "docs") / MANUAL_NAME


def menu(api: Api) -> list:
    """The Mac's menu bar; Windows programs like this one have none. pywebview
    adds the app's own menu, Rediger and Vis."""
    from webview.menu import Menu, MenuAction, MenuSeparator

    def command(title, name):
        return MenuAction(title, lambda: api._send(name))

    return [
        Menu(
            "Arkiv",
            [
                command("Sæt rækker ind", "paste"),
                command("Lav PDF…", "pdf"),
                MenuSeparator(),
                command("Indstillinger…", "settings"),
            ],
        ),
        Menu("Hjælp", [command("Vejledning", "manual")]),
    ]


# pywebview's own words, where the system shows them
DANISH = {
    "global.ok": "OK",
    "global.quit": "Luk",
    "global.cancel": "Annuller",
    "global.saveFile": "Gem fil",
    "cocoa.menu.about": "Om",
    "cocoa.menu.services": "Tjenester",
    "cocoa.menu.view": "Vis",
    "cocoa.menu.edit": "Rediger",
    "cocoa.menu.hide": "Skjul",
    "cocoa.menu.hideOthers": "Skjul andre",
    "cocoa.menu.showAll": "Vis alle",
    "cocoa.menu.quit": "Slut",
    "cocoa.menu.fullscreen": "Brug fuld skærm",
    "cocoa.menu.cut": "Klip",
    "cocoa.menu.copy": "Kopiér",
    "cocoa.menu.paste": "Sæt ind",
    "cocoa.menu.selectAll": "Vælg alle",
    "windows.fileFilter.allFiles": "Alle filer",
    "windows.fileFilter.otherFiles": "Andre filer",
}


def main(debug: bool = False, when_open=None) -> int:
    """Open the window, and run ``when_open(api)`` beside it, if given."""
    log_uncaught_errors()
    area = work_area()
    width, height = fitted(SIZE, area)
    api = Api()
    api._window = webview.create_window(
        "Label Printer",
        url=api._server,
        js_api=api,
        width=width,
        height=height,
        min_size=fitted(SMALLEST, area),
        background_color=BACKGROUND[api._theme()],
        text_select=True,
    )
    api._window.events.loaded += api._on_loaded
    webview.start(
        when_open,
        (api,) if when_open else None,
        localization=DANISH,
        menu=menu(api) if IS_MAC else [],
        icon=None if IS_MAC else str(ICON),
        debug=debug,
    )
    return 0


CHECK_ROWS = [
    ["24-9"] + [""] * 9,
    ["1234", "Vika spisebordsstol, egetræ | stof", "", "", "B", "1", "X", "699 kr (999 kr)", "450", ""],
    ["1235", "Undra tæppe, 250x350 Beige", "", "", "B", "1", "X", "3.499 kr", "", ""],
]


def check(pdf: Path, seconds: float = 60) -> int:
    """Use the window as a person would, without one: put rows in, see the
    label, and save the PDF. tools/check_build.py runs it on the built
    programs. Returns the program's exit code."""
    problems = ["the window never showed a label"]

    def use(api: Api) -> None:
        window, end = api._window, time.monotonic() + seconds
        try:
            while not window.evaluate_js("Boolean(window.labelPrinter)") and time.monotonic() < end:
                time.sleep(0.2)
            text = "\n".join("\t".join(row) for row in CHECK_ROWS)
            window.run_js(f"window.labelPrinter.read({json.dumps(text)})")
            while time.monotonic() < end:
                time.sleep(0.2)
                if window.evaluate_js("Boolean(document.querySelector('.preview img')?.naturalWidth)"):
                    foot = window.evaluate_js("document.querySelector('.region-foot p').textContent")
                    problems[:] = [] if foot == "1 label på 1 side" else [f"it says {foot!r}"]
                    api._save(CHECK_ROWS[1:], pdf)
                    break
        except Exception as error:
            problems.append(repr(error))
        window.destroy()

    main(when_open=use)
    for problem in problems:
        log_error(f"The check: {problem}")
    return bool(problems)
