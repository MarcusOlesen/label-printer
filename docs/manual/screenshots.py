"""Takes the screenshots for the Label Printer manual by driving the real app.

Puts the example rows in, as a person would, and photographs the window through
WebView2's developer port (capture.py). Numbered callouts are placed where the
page says things are, so they stay correct when the layout changes. Used by
make_manual.py; can also be run on its own:

    python docs/manual/screenshots.py

Windows only. The clipboard and the user's own settings aren't touched.
"""

import json
import sys
import tempfile
from pathlib import Path

import pypdfium2
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT / "src"))

import demo_sheet  # noqa: E402
from capture import SCALE, AppWindow, annotate  # noqa: E402

from label_printer.layouts import LAYOUTS  # noqa: E402
from label_printer.parsing import parse_rows  # noqa: E402
from label_printer.pdf import build_pdf, render_label_image  # noqa: E402

SHOTS = ROOT / "build" / "manual-screenshots"
WINDOW = (1120, 720)
ROWS = [
    [varenr, name, mk, order, stand, stk, "X", comment, price, ""]
    for varenr, name, mk, order, stand, stk, comment, price in demo_sheet.DEMO_ROWS
]
LAST_ROW = 2 + len(ROWS)  # in the sheet, below the column names and the batch's name


def save(image, name):
    SHOTS.mkdir(parents=True, exist_ok=True)
    image.save(SHOTS / f"{name}.png")


def middle(box):
    return ((box[0] + box[2]) // 2, (box[1] + box[3]) // 2)


def left_of(box, distance=20):
    return (box[0] - distance * SCALE, middle(box)[1])


def above(box, distance=20):
    return (middle(box)[0], box[1] - distance * SCALE)


def sheet_pictures():
    sheet = demo_sheet.render(selected=False, red_without_price=False)
    numbers, prices = sheet.cell(0, 3, 0, LAST_ROW), sheet.cell(8, 3, 8, LAST_ROW)
    circles = [(1, (middle(numbers)[0], numbers[1] - 64)), (2, (middle(prices)[0], prices[1] - 64))]
    save(annotate(sheet.image, circles, [numbers, prices]), "01_priser")

    sheet = demo_sheet.render(red_without_price=False)
    first, last = sheet.cell(0, 3), sheet.cell(8, LAST_ROW)
    save(
        annotate(sheet.image, [(1, (first[0] - 24, middle(first)[1])), (2, middle(last))], [first, last]),
        "02_kopier",
    )


def paste(app, rows):
    text = "\n".join("\t".join(row) for row in rows)
    app.js(f"window.labelPrinter.read({json.dumps(text)})")
    app.wait("document.querySelector('.preview img')?.naturalWidth")
    app.js("document.activeElement.blur()")


def window_pictures():
    with AppWindow([sys.executable, "-m", "label_printer"], WINDOW) as app:
        paste(app, ROWS)
        app.js("document.querySelector('.field[data-row=\"1\"]').closest('tr')"
               ".dispatchEvent(new MouseEvent('mousedown', { bubbles: true }))")  # fmt: skip
        app.wait("document.querySelector('.preview-title').textContent.endsWith('2')")
        app.js("(note => note && note.remove())(document.querySelector('.region-news .note'))")
        save(app.shot(), "readme_window")
        boxes = {
            "paste": app.box('[data-key="paste-new"]', 2),
            "incomplete": app.box('[data-key="incomplete"]', 2),
            "row": app.box("tr.selected", 0),
            "preview": app.box(".preview", 2),
            "layouts": app.box(".layouts", 2),
            "pdf": app.box('[data-key="pdf"]', 3),
        }
        save(
            annotate(
                app.shot(),
                [
                    (1, (boxes["paste"][2] - 20 * SCALE, boxes["paste"][3] + 14 * SCALE)),
                    (2, (boxes["row"][0] + 24, middle(boxes["row"])[1])),
                    (3, (boxes["preview"][0], boxes["preview"][1])),
                    (4, (boxes["incomplete"][2] + 34, middle(boxes["incomplete"])[1])),
                    (5, left_of(boxes["pdf"], 16)),
                ],
                [boxes["pdf"]],
                scale=SCALE * 0.8,
            ),
            "03_tjek",
        )

        # The layouts and the choices
        area = app.box(".layouts", 8)
        bottom = app.box('[data-key="cut_line"]', 12)[3]
        rows = [app.box(f'[data-key="{key}"]', 2) for key in ("per_stk", "cut_line")]
        shot = annotate(
            app.shot(),
            [(1, (area[2] - 40, area[1] + 34)), *((n, left_of(box, 18)) for n, box in enumerate(rows, 2))],
            scale=SCALE * 0.8,
        )
        save(shot.crop((area[0], area[1], area[2], bottom)), "06_valg")

        # A row without a price
        app.click('[data-key="incomplete"]')
        app.wait("document.activeElement.closest('td.missing')")
        app.wait("document.querySelector('.preview-title').textContent.includes('udskrives ikke')")
        sheet = app.box(".sheet", 0)
        link = app.box('[data-key="incomplete"]', 2)
        app.js("document.querySelector('.sheet').scrollTop = 1e6")
        missing, remove = app.box("tr.selected td.missing", 0), app.box("tr.selected .remove", 0)
        add_row = app.box(".add", 2)
        shot = annotate(
            app.shot(),
            [
                (1, (link[2] + 34, middle(link)[1])),
                (2, (missing[2] - 14 * SCALE, middle(missing)[1])),
                (3, (remove[2] + 6, remove[1] - 10)),
                (4, (add_row[2] + 34, middle(add_row)[1])),
            ],
            [missing],
            scale=SCALE * 0.8,
        )
        save(shot.crop((0, 0, sheet[2] + 24, shot.height)), "05_ret")

        app.click('[data-key="gear"]')
        app.wait("document.querySelector('dialog')")
        box = app.box("dialog", -6)
        save(app.shot().crop(box), "07_indstillinger")


def printed_pictures():
    labels = parse_rows(ROWS)
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "labels.pdf"
        build_pdf(labels[:2], path, cut_line=True)
        document = pypdfium2.PdfDocument(path)
        page = document[0].render(scale=2).to_pil().convert("RGB")
        document.close()
    save(page, "04_ark")

    width, gap = 760, 24
    pictures = [render_label_image(labels[1], width, layout).convert("RGB") for layout in LAYOUTS]
    height = pictures[0].height
    together = Image.new("RGB", (2 * width + gap, 2 * height + gap), "#e4e7ea")
    for index, label in enumerate(pictures):
        together.paste(label, (index % 2 * (width + gap), index // 2 * (height + gap)))
    ImageDraw.Draw(together).rectangle((0, 0, together.width - 1, together.height - 1), outline="#c5cad0")
    save(together, "08_layouts")


def take_all():
    sheet_pictures()
    printed_pictures()
    window_pictures()


if __name__ == "__main__":
    take_all()
    print(f"wrote {SHOTS}")
