"""The window's bridge (web/app.py) and what it serves, without a window."""

import json

import pytest

pytest.importorskip("webview")

from pypdfium2 import PdfDocument  # noqa: E402

from label_printer import settings  # noqa: E402
from label_printer.web import app as web  # noqa: E402
from label_printer.web.server import Server  # noqa: E402

COMPLETE = ["1234", "Vika spisebordsstol", "106753", "200101", "B", "2", "X", "699 kr (999 kr)", "450", ""]
NO_PRICE = ["1247", "Vega sofabord", "101338", "200114", "B", "1", "X", "OBS: delvis vare (del 2/2)", "", ""]
HEADING = ["24-9"] + [""] * 9


def text(*rows):
    return "\n".join("\t".join(row) for row in rows)


class Window:
    """Chooses ``path`` in the save dialog."""

    def __init__(self, path):
        self.path = path

    def create_file_dialog(self, *_, **options):
        self.options = options
        return self.path and (str(self.path),)


@pytest.fixture
def api(tmp_path, monkeypatch):
    monkeypatch.setattr(settings, "data_dir", lambda: tmp_path / "settings")
    opened = []
    monkeypatch.setattr(web, "open_file", opened.append)
    api = web.Api()
    api._window = Window(tmp_path / "labels.pdf")
    api.opened = opened
    return api


def test_pasted_rows_are_kept_as_they_are_and_headings_left_out(api):
    names = ["Varenummer", "Varenavn"] + [""] * 8
    answer = api.read(text(HEADING, names, COMPLETE, [""] * 10, NO_PRICE))
    assert answer == {"rows": [COMPLETE, NO_PRICE], "headings": ["24-9"]}


def test_a_number_alone_in_column_a_is_not_an_item(api):
    assert api.read(text(["1235"] + [""] * 9, COMPLETE))["rows"] == [COMPLETE]


@pytest.mark.parametrize("pasted", ["", "\n\n", "24-9"])
def test_nothing_to_paste(api, pasted):
    assert api.read(pasted)["error"]["title"] == "Der er ingen rækker at sætte ind"


def test_a_selection_without_the_price_is_refused(api):
    assert api.read(text(COMPLETE[:8]))["error"]["title"] == "Der mangler kolonner"


def test_what_is_missing_and_how_the_prices_were_read(api):
    answer = api.check([COMPLETE, [""] * 10, NO_PRICE])
    assert (answer["labels"], answer["pages"]) == (1, 1)
    assert answer["rows"]["0"] == {"missing": [], "empty": [], "vejl": "999,-", "pris": "450,-"}
    assert answer["rows"]["2"]["missing"] == [8]
    assert answer["rows"]["2"]["empty"] == [7]
    assert "1" not in answer["rows"]


def test_one_label_per_piece(api):
    api.change_setting("per_stk", True)
    assert api.check([COMPLETE])["labels"] == 2


def test_preview_in_every_layout_also_of_an_incomplete_row(api):
    for row in (COMPLETE, NO_PRICE, ["1"] + [""] * 9):
        answer = api.preview(row)
        assert answer["label"].startswith("data:image/png;base64,")
        assert set(answer["layouts"]) == set(web.LAYOUTS)
    assert api.preview([""] * 10)["label"] is None


def test_pdf_is_saved_and_opened(api, tmp_path):
    answer = api.make_pdf([COMPLETE, NO_PRICE, COMPLETE, COMPLETE])
    assert answer == {"pdf": {"name": "labels.pdf", "folder": str(tmp_path)}}
    assert api.opened == [tmp_path / "labels.pdf"]
    pdf = PdfDocument(tmp_path / "labels.pdf")
    assert len(pdf) == 2
    pdf.close()


def test_cancelling_the_save_dialog_saves_nothing(api, tmp_path):
    api._window.path = None
    assert api.make_pdf([COMPLETE]) == {"pdf": None}
    assert not (tmp_path / "labels.pdf").exists()


def test_a_pdf_that_is_open_elsewhere(api, monkeypatch):
    def locked(*_):
        raise PermissionError

    monkeypatch.setattr(web, "build_pdf", locked)
    assert api.make_pdf([COMPLETE])["error"]["title"] == "PDF'en kunne ikke gemmes"


def test_settings_are_remembered_and_4_3s_layout_is_kept(api):
    path = settings.settings_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"default_layout": "modern"}), encoding="utf-8")
    assert settings.load_settings() == settings.DEFAULTS | {"default_layout": "modern"}
    api.change_setting("cut_line", True)
    assert settings.load_settings()["cut_line"] is True
    assert "error" in api.change_setting("default_layout", "no such layout")


@pytest.mark.parametrize(
    ("path", "host", "status"),
    [
        ("/", "127.0.0.1:1234", "200 OK"),
        ("/app.js", "127.0.0.1:1234", "200 OK"),
        ("/../app.py", "127.0.0.1:1234", "404 Not Found"),
        ("/", "example.com", "404 Not Found"),
    ],
)
def test_server(path, host, status):
    answers = []
    body = Server(lambda: "dark")(
        {"PATH_INFO": path, "HTTP_HOST": host}, lambda status, headers: answers.append(status)
    )
    assert answers == [status]
    if path == "/" and status == "200 OK":
        assert b'data-theme="dark"' in body[0]
