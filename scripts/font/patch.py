"""
Adds the icons of a symbols font to another font, for terminals without a fallback font, like Alacritty on Windows.
Needs fontTools, `pip install fonttools`.

    python scripts/font/patch.py
"""

from pathlib import Path

from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.recordingPen import DecomposingRecordingPen
from fontTools.pens.transformPen import TransformPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont

FOLDER = Path(__file__).resolve().parents[2] / "static" / "font"
BASE = FOLDER / "iosevka-custom-regular.ttf"
SYMBOLS = FOLDER / "nerdfont-symbols-regular.ttf"
OUTPUT = FOLDER / "iosevka-custom-regular-nerdfont.ttf"
FAMILY = "Iosevka Custom Nerdfont"
# An icon can be wider than one cell, what follows it is usually a space.
CELLS_WIDE = 1.7
HEIGHT_OVER_CAPITALS = 1.15
# The flag of a point that marks overlapping contours, only the first point of a glyph can have it.
OVERLAP_SIMPLE = 0x40


def patch() -> int:
    font = TTFont(BASE)
    symbols = TTFont(SYMBOLS)
    cell = font["hmtx"][font.getBestCmap()[ord("a")]][0]
    capitals = font["OS/2"].sCapHeight
    present = font.getBestCmap()
    drawings = symbols.getGlyphSet()

    order = list(font.getGlyphOrder())
    added = {}
    for codepoint, source in sorted(symbols.getBestCmap().items()):
        if codepoint in present:
            continue
        recording = DecomposingRecordingPen(drawings)
        drawings[source].draw(recording)
        bounds = BoundsPen(drawings)
        recording.replay(bounds)
        pen = TTGlyphPen(None)
        if bounds.bounds:
            left, bottom, right, top = bounds.bounds
            scale = min(cell * CELLS_WIDE / (right - left), capitals * HEIGHT_OVER_CAPITALS / (top - bottom))
            # Centered in the cell, or from its left edge when wider than it, and centered on the capitals.
            x = max((cell - (right - left) * scale) / 2, 0) - left * scale
            y = capitals / 2 - (bottom + top) / 2 * scale
            recording.replay(TransformPen(pen, (scale, 0, 0, scale, x, y)))
        name = f"icon{codepoint:X}"
        glyph = pen.glyph()
        font["glyf"][name] = glyph
        glyph.recalcBounds(font["glyf"])
        font["hmtx"][name] = (cell, getattr(glyph, "xMin", 0))
        order.append(name)
        added[codepoint] = name

    font.setGlyphOrder(order)
    font["glyf"].glyphOrder = order
    for table in font["cmap"].tables:
        if table.isUnicode():
            # The format 4 tables only reach the first plane.
            table.cmap.update({c: n for c, n in added.items() if table.format != 4 or c <= 0xFFFF})
    _rename(font)
    _clean_flags(font)
    font.save(OUTPUT)
    return len(added)


def _clean_flags(font: TTFont) -> None:
    """Saving again can leave that flag on other points, and browsers then reject the whole font."""
    glyphs = font["glyf"]
    for name in font.getGlyphOrder():
        glyph = glyphs[name]
        if glyph.numberOfContours > 0:
            for point in range(1, len(glyph.flags)):
                glyph.flags[point] &= ~OVERLAP_SIMPLE


def _rename(font: TTFont) -> None:
    """A new family name, so it installs next to the original."""
    names = {1: FAMILY, 4: FAMILY, 6: f"{FAMILY.replace(' ', '')}-Regular", 16: FAMILY}
    # DirectWrite also groups by the WWS family name, 21, and the unique id, 3.
    names |= {3: f"{FAMILY} Regular", 21: FAMILY}
    for record in font["name"].names:
        if record.nameID in names:
            record.string = names[record.nameID]


if __name__ == "__main__":
    print(f"added {patch()} icons to {OUTPUT.name}")
