"""Builds the Danish user manual, docs/Label-Printer-Vejledning.pdf.

    python docs/manual/make_manual.py            # new screenshots + PDF
    python docs/manual/make_manual.py --no-shots # reuse existing screenshots

The first page is the four steps of everyday use, and each step has a page of
its own. What is only needed now and then comes after them.

The screenshots come from screenshots.py, which drives the real app, and the
examples of prices are worked out by the program's own code, so the manual
shows the program as it is. The PDF is kept in git, so the installers can be
built without taking screenshots: build it again after changing how the
program looks or works. The page design is shared with the Label Miner manual
(manual_style.py).
"""

import argparse
import sys
from pathlib import Path

from PIL import Image as PILImage
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import PageBreak, Spacer, Table, TableStyle

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT / "src"))

import manual_style as M  # noqa: E402
from manual_style import (  # noqa: E402
    BODY,
    GAP,
    H2,
    LEAD,
    SMALL,
    Num,
    callouts,
    colour_table,
    framed,
    front_title,
    link,
    note,
    p,
    section,
    two_col,
)  # fmt: skip
from screenshots import SHOTS  # noqa: E402

from label_printer import __version__  # noqa: E402
from label_printer.parsing import format_dkk, parse_vejl  # noqa: E402
from label_printer.web.app import ICON, MANUAL_NAME  # noqa: E402

SHOTS.mkdir(parents=True, exist_ok=True)
M.use_screenshots(SHOTS)
OUT = ROOT / "docs" / MANUAL_NAME
# GitHub sends these on to the newest version, whatever its number is
DOWNLOADS = "https://github.com/MarcusOlesen/label-printer/releases/latest"
WINDOWS_FILE, MAC_FILE = "Label-Printer-Setup.exe", "Label-Printer-Mac.dmg"
W = M.CONTENT_W
HALF = (W - GAP) / 2


# What everyday use is, in order: (key, title, what to do)
STEPS = [
    (
        "trin1",
        "Udfyld priserne i Google Sheets",
        "Skriv <b>Varenummer</b> (kolonne A) og <b>Pris pr stk</b> (kolonne I) på rækkerne.",
    ),
    (
        "trin2",
        "Kopiér rækkerne",
        "Markér dem fra <b>kolonne A</b> til og med <b>Pris pr stk</b>, og tryk på <b>Ctrl+C</b> "
        "(<b>⌘C</b> på Mac).",
    ),
    (
        "trin3",
        "Sæt ind, og tjek",
        "Åbn Label Printer, og tryk på <b>Ctrl+V</b> (<b>⌘V</b> på Mac). Klik på en række for at se "
        "dens label.",
    ),
    (
        "trin4",
        "Lav PDF, udskriv og klip",
        "Klik på <b>Lav PDF</b>. Udskriv i <b>faktisk størrelse</b>, og klip arkene over på midten.",
    ),
]
DETAILS = [
    ("ret", "Ret, tilføj og fjern rækker"),
    ("layout", "Layout og valg"),
    ("priser", "Sådan læses priser og navne"),
    ("taster", "Genvejstaster og indstillinger"),
    ("fejl", "Hvis noget går galt"),
    ("installation", "Hent eller opdatér programmet"),
]
TITLE = dict(DETAILS)
STEP_TITLE = ParagraphStyle(
    "StepTitle", parent=BODY, fontName="UI-B", fontSize=13.5, leading=17, spaceAfter=0
)
STEP_TEXT = ParagraphStyle("StepText", parent=BODY, spaceAfter=0)
RIGHT = ParagraphStyle("Right", parent=SMALL, alignment=M.TA_RIGHT, spaceAfter=0)


def plain_table(rows, widths, padding, line=True, valign="MIDDLE"):
    t = Table(rows, colWidths=widths)
    style = [
        ("VALIGN", (0, 0), (-1, -1), valign),
        ("LEFTPADDING", (0, 0), (-1, -1), 0),
        ("RIGHTPADDING", (0, 0), (-1, -1), 10),
        ("TOPPADDING", (0, 0), (-1, -1), padding),
        ("BOTTOMPADDING", (0, 0), (-1, -1), padding),
    ]
    if line:
        style.append(("LINEBELOW", (0, 0), (-1, -2), 0.5, M.RULE))
    t.setStyle(TableStyle(style))
    t.hAlign = "LEFT"
    return t


def page_number(key):
    return p(f'<a href="#{key}">side {M.SECTION_PAGES.get(key, "")}</a>', RIGHT)


def step_page(number, picture, image_width, items, *more, lead=None):
    """A step with its picture, and what the numbers on the picture are."""
    key, title, what = STEPS[number - 1]
    text = [callouts(list(enumerate(items, 1)), W - image_width - GAP), *more]
    return [
        *section(title, key, f"Trin {number}", lead or what),
        two_col(framed(picture, image_width), text, image_width),
        PageBreak(),
    ]


def detail_page(key, picture, size, items, *more, lead=None):
    max_width, max_height = size
    w, h = PILImage.open(SHOTS / f"{picture}.png").size
    width = min(max_width, max_height * w / h)
    return [
        *section(TITLE[key], key, "Detaljer", lead),
        two_col(
            framed(picture, width),
            [callouts(list(enumerate(items, 1)), W - width - GAP), *more],
            width,
        ),
        PageBreak(),
    ]


def front_page():
    steps = [
        [
            Num(i, 26),
            [p(link(key, title), STEP_TITLE), p(what, STEP_TEXT)],
            page_number(key),
        ]
        for i, (key, title, what) in enumerate(STEPS, 1)
    ]
    rows = [[p(link(key, title), STEP_TEXT), page_number(key)] for key, title in DETAILS]
    half = (len(rows) + 1) // 2
    columns = [plain_table(part, [HALF - 70, 70], 2.5) for part in (rows[:half], rows[half:])]
    return [
        front_title("Label Printer", ICON),
        Spacer(1, 8),
        p("Fra rækker i Google Sheets til labels med priser – i fire trin.", LEAD),
        plain_table(steps, [42, W - 112, 70], 9),
        Spacer(1, 14),
        p("Detaljer, når du får brug for dem", H2),
        two_col(*columns, HALF),
        Spacer(1, 10),
        p(
            f"Har du ikke programmet endnu? {link('installation', 'Hent den nyeste version')}. "
            "I programmet åbner du vejledningen under <b>⚙</b> → <b>Vejledning</b>.",
            SMALL,
        ),
        PageBreak(),
    ]


def step_pages():
    return [
        *step_page(
            1,
            "01_priser",
            560,
            [
                "<b>Varenummer</b> er butikkens eget nummer. Det står nederst på labelen.",
                "<b>Pris pr stk</b> er vores pris.",
            ],
            note(
                "Resten af rækken kommer fra Label Miner. <b>Vejledende priser</b> bliver til "
                f"»Vejl. salgspris« på labelen. {link('priser', 'Se hvordan prisen læses')}"
            ),
            lead="Skriv <b>Varenummer</b> og <b>Pris pr stk</b> på de rækker, der skal have en label.",
        ),
        *step_page(
            2,
            "02_kopier",
            560,
            [
                "Klik på den første række i <b>kolonne A</b>.",
                "Hold <b>Shift</b> nede, og klik på den sidste række i <b>Pris pr stk</b>. "
                "Du må gerne tage flere kolonner med.",
                "Tryk på <b>Ctrl+C</b> (<b>⌘C</b> på Mac).",
            ],
            note(
                "Begynd altid i <b>kolonne A</b>. Ellers havner tallene i de forkerte felter. Kommer "
                "overskrifterne eller mappens navn (fx <i>24-9</i>) med, gør det ikke noget."
            ),
            lead="Markér alle de rækker, du vil have labels til.",
        ),
        *step_page(
            3,
            "03_tjek",
            540,
            [
                "Tryk på <b>Ctrl+V</b> (<b>⌘V</b> på Mac), eller klik på <b>Sæt nye ind</b>. Første gang "
                "hedder knappen <b>Sæt ind</b>.",
                "<b>Klik på en række.</b>",
                "Her ser du dens label, som den bliver udskrevet.",
                "Her står, hvor mange rækker der mangler noget. De bliver ikke udskrevet. "
                f"{link('ret', 'Ret dem')}",
                "Er alt rigtigt, så klik på <b>Lav PDF</b>.",
            ],
        ),
        *section(STEPS[3][1], "trin4", "Trin 4", STEPS[3][2]),
        two_col(
            framed("04_ark", 270),
            [
                callouts(
                    [
                        (1, "Klik på <b>Lav PDF</b>, og vælg, hvor filen skal gemmes. Så åbner den."),
                        (
                            2,
                            "Udskriv på A4 på højkant. Vælg <b>Faktisk størrelse</b> eller <b>100 %</b>, "
                            "ikke »Tilpas til side«.",
                        ),
                        (3, "Klip hvert ark over på midten. Der er to labels på hvert ark."),
                    ],
                    W - 270 - GAP,
                ),
                note(
                    "Vil du have en streg at klippe efter, så slå <b>Skærelinje midt på siden</b> til, "
                    f"før du laver PDF'en. {link('layout', 'Layout og valg')}"
                ),
            ],
            270,
        ),
        PageBreak(),
    ]


def detail_pages():
    examples = [
        ("3.499 kr", "Én pris."),
        ("4.999 kr (6.999 kr)", "Tilbudspris og normalpris: den højeste bruges."),
        ("1234 4321", "To priser uden kr: den højeste bruges."),
        ("~1699", "Tegn foran prisen gør ikke noget."),
        ("OBS: delvis vare (del 1/2)", "Ingen pris. »Vejl. salgspris« står tom på labelen."),
    ]
    prices = [[cell, f"<b>{format_dkk(parse_vejl(cell)) or '(tom)'}</b>", text] for cell, text in examples]
    keys = [
        ["Ctrl+V", "Sæt rækker ind"],
        ["Ctrl+P", "Lav PDF"],
        ["Enter eller ↓", "Samme felt i næste række"],
        ["↑", "Samme felt i rækken over"],
        ["Ctrl+,", "Indstillinger"],
    ]
    trouble = [
        [
            "»Der er ingen rækker at sætte ind«",
            f"Kopiér rækkerne i Google Sheets først. {link('trin2', 'Se trin 2')}",
        ],
        [
            "»Der mangler kolonner«",
            "Markeringen nåede ikke ud til <b>Pris pr stk</b>. Markér fra kolonne A, og kopiér igen.",
        ],
        [
            "Navne og tal står i de forkerte kolonner",
            "Markeringen begyndte ikke i kolonne A. Klik på <b>Fortryd</b>, og kopiér rækkerne igen.",
        ],
        [
            "En række bliver ikke udskrevet",
            f"Der mangler varenummer, navn eller pris. {link('ret', 'Skriv det i rækken')}",
        ],
        [
            "Den vejledende pris er forkert",
            f"Ret teksten i <b>Vejl. pris</b>, så kun den rigtige pris står der. "
            f"{link('priser', 'Sådan læses prisen')}",
        ],
        [
            "Labelen er for lille, eller den bliver klippet skævt",
            "Udskriv igen, og vælg <b>Faktisk størrelse</b> eller <b>100 %</b>.",
        ],
        ["»PDF'en kunne ikke gemmes«", "Luk den gamle PDF, og klik på <b>Lav PDF</b> igen."],
    ]
    return [
        *detail_page(
            "ret",
            "05_ret",
            (430, 400),
            [
                "Klik her for at gå til den næste række, der mangler noget.",
                "Skriv det, der mangler, hvor der står <b>Mangler</b>. Du kan rette alle felter på "
                "samme måde.",
                "<b>Krydset</b> fjerner rækken. Klik på <b>Fortryd</b> øverst, hvis det var forkert.",
                "<b>Tilføj række</b>, hvis du vil skrive en label selv.",
            ],
            note(
                "<b>Flere priser på én gang:</b> Kopiér priserne i Google Sheets, klik på den første pris "
                "i Label Printer, og sæt ind. De bliver fyldt i nedad."
            ),
            Spacer(1, 8),
            note(
                "<b>Flere portioner:</b> Nye rækker erstatter de gamle. Klik på <b>Behold begge</b>, hvis "
                "de skal udskrives sammen."
            ),
            Spacer(1, 8),
            p("Det, du retter her, bliver ikke ændret i Google Sheets. Ret det også der.", SMALL),
            lead="Du kan rette direkte i tabellen.",
        ),
        *section(TITLE["layout"], "layout", "Detaljer", "Programmet husker dine valg til næste gang."),
        two_col(
            [
                framed("06_valg", 330),
                Spacer(1, 12),
                callouts(
                    [
                        (1, "<b>Layout:</b> Klik på det, du vil bruge. Det gælder alle labels."),
                        (
                            2,
                            "<b>Én label pr. stk:</b> En række med STK 2 giver to labels. Ellers får hver "
                            "række én.",
                        ),
                        (3, "<b>Skærelinje midt på siden:</b> en stiplet linje at klippe efter."),
                    ],
                    330,
                ),
            ],
            [
                framed("08_layouts", W - 330 - GAP),
                Spacer(1, 6),
                p("Øverst: Klassisk og Klassisk – pæne navne. Nederst: Moderne og Stor pris.", SMALL),
            ],
            330,
        ),
        PageBreak(),
        *section(
            TITLE["priser"],
            "priser",
            "Detaljer",
            "Er prisen læst ud af en længere tekst, står den under teksten i tabellen.",
        ),
        colour_table(
            ["Der står i Vejledende priser", "På labelen", "Hvorfor"],
            prices,
            [W * 0.32, W * 0.18, W * 0.5],
            ("neutral", "good", "neutral"),
        ),
        Spacer(1, 12),
        p(
            "<b>Vores pris</b> er det første tal i <b>Pris pr stk</b>. Du kan skrive <i>2500</i>, "
            "<i>2.500</i> eller <i>2.500 kr</i>."
        ),
        p(
            "<b>Navnet:</b> Klassisk skriver hele navnet med fed. De andre layouts deler det ved "
            "<b>|</b>, eller ved det første komma, hvis der ikke er nogen <b>|</b>. Resten står med "
            "mindre skrift under."
        ),
        PageBreak(),
        *section(TITLE["taster"], "taster", "Detaljer"),
        two_col(
            [
                p("Genvejstaster", H2),
                colour_table(["Tast", "Gør"], keys, [HALF * 0.32, HALF * 0.68], ("accent", "neutral")),
                Spacer(1, 6),
                p("På Mac bruger du ⌘ i stedet for Ctrl.", SMALL),
            ],
            [
                p("Indstillinger", H2),
                p("Klik på <b>⚙</b> øverst til højre."),
                framed("07_indstillinger", 330),
                Spacer(1, 10),
                p("<b>Lyst eller mørkt:</b> Auto følger computeren."),
                p("<b>Vejledning</b> åbner denne vejledning. Ved siden af står din version."),
            ],
            HALF,
        ),
        PageBreak(),
        *section(TITLE["fejl"], "fejl", "Detaljer"),
        colour_table(["Det sker", "Gør sådan"], trouble, [W * 0.4, W * 0.6], ("bad", "good")),
        PageBreak(),
    ]


def download_button(text, file):
    """A button that downloads the file from the newest release on GitHub."""
    style = ParagraphStyle("Button", parent=BODY, fontName="UI-B", textColor=M.colors.white, spaceAfter=0)
    address = f"{DOWNLOADS}/download/{file}"
    t = Table([[p(f'<a href="{address}" color="white">{text}</a>', style)]], colWidths=[HALF])
    t.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), M.ORANGE),
                ("LEFTPADDING", (0, 0), (-1, -1), 14),
                ("TOPPADDING", (0, 0), (-1, -1), 9),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 11),
            ]
        )
    )
    t.hAlign = "LEFT"
    return t


def installation_page():
    return [
        *section(
            TITLE["installation"],
            "installation",
            "Detaljer",
            "Knapperne henter altid den nyeste version fra "
            f"<link href='{DOWNLOADS}' "
            "color='#0B5CAD'>github.com/MarcusOlesen/label-printer/releases/latest</link>.",
        ),
        two_col(
            [
                download_button("Hent til Windows", WINDOWS_FILE),
                Spacer(1, 12),
                callouts(
                    [
                        (1, f"Dobbeltklik på <b>{WINDOWS_FILE}</b>, når den er hentet."),
                        (
                            2,
                            "Står der »Windows beskyttede din pc«, så klik på <b>Flere oplysninger</b> og "
                            "derefter på <b>Kør alligevel</b>.",
                        ),
                        (3, "Følg installationen. Du skal ikke bruge en administratoradgangskode."),
                        (4, "Åbn <b>Label Printer</b> fra skrivebordet eller Start-menuen."),
                    ],
                    HALF,
                ),
            ],
            [
                download_button("Hent til Mac (M1 eller nyere)", MAC_FILE),
                Spacer(1, 12),
                callouts(
                    [
                        (1, f"Åbn <b>{MAC_FILE}</b>, og træk <b>Label Printer</b> over i <b>Programmer</b>."),
                        (
                            2,
                            "Åbn Label Printer. Siger Mac'en, at den ikke kan kontrollere programmet, "
                            "så klik på "
                            "<b>Færdig</b>.",
                        ),
                        (
                            3,
                            "Åbn <b>Systemindstillinger → Anonymitet &amp; sikkerhed</b>, rul ned, "
                            "og klik på "
                            "<b>Åbn alligevel</b>. Det er kun første gang.",
                        ),
                    ],
                    HALF,
                ),
            ],
            HALF,
        ),
        Spacer(1, 12),
        note(
            "<b>Opdatering:</b> Luk Label Printer, og gør det samme igen. Den nye version erstatter "
            "den gamle, og dine "
            "indstillinger bliver husket. Du kan se din version nederst under <b>⚙</b>."
        ),
    ]


def build_story():
    return [*front_page(), *step_pages(), *detail_pages(), *installation_page()]


def build_pdf() -> Path:
    return M.build_document(
        OUT,
        build_story,
        title="Label Printer – Vejledning",
        subject=f"Brugervejledning til Label Printer {__version__}",
        footer=f"Label Printer {__version__}  ·  Vejledning",
    )


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--no-shots", action="store_true", help="reuse existing screenshots")
    args = parser.parse_args()
    if not args.no_shots:
        import screenshots

        screenshots.take_all()
    print(f"wrote {build_pdf()}")


if __name__ == "__main__":
    main()
