"""Draws the Mac's icon, packaging/label_printer.icns (kept in git):

    python packaging/make_mac_icon.py

The same price tag as on the Windows icon (make_icon.py), but in the shape a
Mac's icons have: a rounded square with room around it.
"""

from pathlib import Path

from make_icon import CARD, ORANGE, WHITE, font
from PIL import Image, ImageDraw, ImageFilter

SIZE = 1024
DETAIL = 4  # drawn this much larger, then scaled down: smooth edges
# Apple's template: the square is 824 of the 1024, with corners of 185
EDGE, CORNER = 100, 185


def scaled(*values):
    return [value * DETAIL for value in values]


def layer():
    image = Image.new("RGBA", (SIZE * DETAIL, SIZE * DETAIL))
    return image, ImageDraw.Draw(image)


def draw_icon():
    icon, draw = layer()
    square = scaled(EDGE, EDGE, SIZE - EDGE, SIZE - EDGE)
    draw.rounded_rectangle(square, CORNER * DETAIL, fill=CARD)

    tag, draw_tag = layer()
    corners = [(238, 512), (376, 354), (770, 354), (770, 670), (376, 670)]
    outline = [tuple(scaled(*corner)) for corner in corners]
    draw_tag.polygon(outline, fill=ORANGE)
    draw_tag.line([*outline, outline[0]], fill=ORANGE, width=62 * DETAIL, joint="curve")
    for x, y in corners:  # round the corners the line join leaves square
        draw_tag.ellipse(scaled(x - 31, y - 31, x + 31, y + 31), fill=ORANGE)
    draw_tag.ellipse(scaled(292, 476, 364, 548), fill=CARD)
    draw_tag.text(tuple(scaled(590, 503)), "kr", font=font(268 * DETAIL), fill=WHITE, anchor="mm")
    icon.alpha_composite(tag.rotate(20, Image.Resampling.BICUBIC, center=tuple(scaled(512, 512))))

    # Apple's template has a soft shadow under the square
    shadow, draw_shadow = layer()
    moved = [v + o for v, o in zip(square, scaled(0, 12, 0, 12), strict=True)]
    draw_shadow.rounded_rectangle(moved, CORNER * DETAIL, fill=(0, 0, 0, 76))
    shadow = shadow.resize((SIZE, SIZE), Image.Resampling.LANCZOS).filter(ImageFilter.GaussianBlur(10))
    shadow.alpha_composite(icon.resize((SIZE, SIZE), Image.Resampling.LANCZOS))
    return shadow


if __name__ == "__main__":
    draw_icon().save(Path(__file__).with_name("label_printer.icns"))
