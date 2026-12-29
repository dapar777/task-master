"""Kresby režimu Mravenci jako vrstvy vektorových cest (parita s `ui/tasks/AntsArt.kt`).

Vrstva = (cesta, výplň, obrys, tloušťka obrysu[, čárkování]); barvy jsou jména
z `theme.Soil`. Cesty používají jen to, co umí SVG i androidí PathParser.
"""

from __future__ import annotations

from PySide6.QtCore import QRectF
from PySide6.QtGui import QPainter
from PySide6.QtSvg import QSvgRenderer

from .. import theme


def circle(cx: float, cy: float, r: float) -> str:
    return f"M{cx - r} {cy}a{r} {r} 0 1 0 {2 * r} 0a{r} {r} 0 1 0 {-2 * r} 0Z"


def ellipse(cx: float, cy: float, rx: float, ry: float) -> str:
    return f"M{cx - rx} {cy}a{rx} {ry} 0 1 0 {2 * rx} 0a{rx} {ry} 0 1 0 {-2 * rx} 0Z"


# --- scéna 364 × 172 ---------------------------------------------------------
SCENE_W, SCENE_H = 364, 172
GROUND = 58
SCENE = (
    ("M0 58H364V172H0Z", "soil", None, 0),
    ("M254 59Q274 34 302 31Q332 34 350 59Z", "mound", None, 0),
    ("M303 39C304 78 282 84 240 106", None, "cave", 13),
    ("M92 118H130", None, "cave", 12),
    (ellipse(60, 117, 42, 29), "cave", None, 0),
    ("M144 85H220A28 28 0 0 1 248 113V121A28 28 0 0 1 220 149H144A28 28 0 0 1 116 121V113A28 28 0 0 1 144 85Z",
     "cave", None, 0),
    (ellipse(316, 132, 30, 21), None, "cave", 2, (5, 5)),
    ("M311 128Q311 123 316 123T321 127Q321 130 316 133V135M316 140V140.5", None, "cave", 2.5),
)
SLOTS_X, SLOTS_Y, SLOT = 126, 95, 23     # mřížka 5 × 2 míst na sousta
FIND_AT = (38, 95, 44)                   # x, y, velikost nálezu v poslední komůrce
COOKIE_AT = (14, 12)                     # sušenka 48 × 48
NOTCH_R = 8.5
NOTCHES = ((43.5, 16.5), (44.5, 33.5), (30.5, 1.5), (2.5, 18.5))   # středy kousnutí na sušence
ANT_WAIT_X, ANT_HOME_X, ANT_TRAIL_X, ANT_STEP = 66, 290, 226, 36
ANT_Y, ANT_W, ANT_H = 35, 28, 26
ANT_QUEUE_STEP = 31                      # při práci čekají u sušenky, první na ANT_WAIT_X

COOKIE = (
    (circle(24, 24, 22), "cookie", "crust", 2),
    (circle(15, 17, 3), "chip", None, 0), (circle(20, 32, 3), "chip", None, 0),
    (circle(29, 22, 3), "chip", None, 0), (circle(12, 27, 2), "chip", None, 0),
)
# mravenec se soustem, 28 × 26 (hlavou doprava)
ANT = (
    ("M11 19.5L8 25M14 20L14 25.5M17 19.5L20.5 25M21 15Q22 11 26 10.5M22 16Q24 13 27 14", None, "ant", 1.5),
    (ellipse(6.5, 18, 5.5, 4), "ant", None, 0), (ellipse(14, 18.5, 3.5, 2.5), "ant", None, 0),
    (circle(20.5, 17.5, 3.2), "ant", None, 0),
    ("M9 14L8 7L12 2L18 3L20 9L17 14Z", "crumb", "crust", 1.3),
    (circle(13, 8, 1.4), "chip", None, 0),
)
ANT_BODY = ANT[:4]                       # tentýž bez sousta
# sousto na svém místě v komůrce, 20 × 20
CRUMBS = (
    ("M4 8Q2 3 9 1.5T18 6Q20 13 15 17.5T4 16Q1 12 4 8Z",),
    ("M7 2Q14 0 18 5T18 15Q12 20 6 18T1 10Q2 4 7 2Z",),
    ("M5 3Q12 1 17 4T19 13Q16 19 9 19T1 13Q1 6 5 3Z",),
)
EMPTY_SLOT = (circle(10, 10, 9), None, "dash", 1.5, (3, 3))

# --- nálezy 48 × 48, pořadí jako `ants.FINDS` --------------------------------
FINDS = (
    (("M12 22Q12 40 24 45Q36 40 36 22Z", "orange", None, 0),
     ("M9 22Q9 11 24 11T39 22Q32 26 24 26T9 22Z", "brown", None, 0),
     ("M24 11Q24 6 28 4", None, "brown", 3.5)),
    ((circle(24, 24, 17), "teal", None, 0), (circle(24, 24, 12.5), None, "teal_dark", 2),
     (circle(20, 20, 2.3), "cave", None, 0), (circle(28, 20, 2.3), "cave", None, 0),
     (circle(20, 28, 2.3), "cave", None, 0), (circle(28, 28, 2.3), "cave", None, 0)),
    ((circle(15, 24, 8), None, "gold", 5), ("M23 24H42M36 24V32M42 24V30", None, "gold", 5)),
    ((circle(24, 24, 17), "violet", None, 0), ("M12 30Q18 16 36 16Q30 32 12 30Z", "cream", None, 0),
     (circle(18, 15, 3), "cream", None, 0)),
    ((circle(24, 24, 17), "gold", None, 0), (circle(24, 24, 12.5), None, "crust", 2),
     ("M21 20L25 17V31", None, "crust", 3)),
    ((circle(24, 9, 3), None, "gold", 2.5),
     ("M24 11Q35 12 35 25Q35 33 39 37H9Q13 33 13 25Q13 12 24 11Z", "gold", None, 0),
     (circle(24, 40, 4), "brown", None, 0)),
    (("M37 7Q15 11 13 37Q33 34 37 7Z", "cream", None, 0), ("M9 42L31 15", None, "silver", 2.4)),
    (("M24.0 7.5L28.7 19.0L41.1 19.9L31.6 28.0L34.6 40.1L24.0 33.5L13.4 40.1L16.4 28.0L6.9 19.9L19.3 19.0Z",
      "orange", "gold", 2),),
)


def layers_svg(layers, dx: float = 0, dy: float = 0, scale: float = 1.0) -> str:
    """Skupina vrstev jako kus SVG posunutý na (dx, dy)."""
    colors = theme.soil()
    out = [f'<g transform="translate({dx} {dy}) scale({scale})" stroke-linecap="round" stroke-linejoin="round">']
    for d, fill, stroke, width, *dash in layers:
        fill_c = getattr(colors, fill) if fill else "none"
        attrs = f'fill="{fill_c}"'
        if stroke:
            attrs += f' stroke="{getattr(colors, stroke)}" stroke-width="{width}"'
        if dash:
            attrs += f' stroke-dasharray="{dash[0][0]} {dash[0][1]}"'
        out.append(f'<path d="{d}" {attrs}/>')
    out.append("</g>")
    return "".join(out)


def waiting_ant_svg() -> str:
    """Mravenec bez sousta otočený k sušence (doleva)."""
    return f'<g transform="translate({ANT_W} 0) scale(-1 1)">{layers_svg(ANT_BODY)}</g>'


def slots_svg(filled: int, dx: float, dy: float) -> str:
    """Deset míst v komůrce, prvních `filled` obsazených."""
    out = []
    for i in range(10):
        row, col = divmod(i, 5)
        layer = (*CRUMBS[i % len(CRUMBS)], "crumb", None, 0) if i < filled else EMPTY_SLOT
        out.append(layers_svg((layer,), dx + col * SLOT, dy + row * SLOT))
    return "".join(out)


def scene_svg(in_room: int, last_find: int | None, bites: int) -> str:
    """Celá scéna bez mravenců."""
    sky = theme.soil().sky
    cx, cy = COOKIE_AT
    parts = [f'<rect width="{SCENE_W}" height="{SCENE_H}" fill="{sky}"/>', layers_svg(SCENE),
             layers_svg(COOKIE, cx, cy)]
    for x, y in NOTCHES[:bites]:
        parts.append(f'<circle cx="{cx + x}" cy="{cy + y}" r="{NOTCH_R}" fill="{sky}"/>')
    if last_find is not None:
        x, y, size = FIND_AT
        parts.append(layers_svg(FINDS[last_find], x, y, size / 48))
    parts.append(slots_svg(in_room, SLOTS_X, SLOTS_Y))
    return "".join(parts)


def paint(p: QPainter, body: str, rect: QRectF, w: float, h: float) -> None:
    """Vykreslí SVG obsah o rozměru w × h do obdélníku."""
    svg = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}">{body}</svg>'
    QSvgRenderer(svg.encode()).render(p, rect)
