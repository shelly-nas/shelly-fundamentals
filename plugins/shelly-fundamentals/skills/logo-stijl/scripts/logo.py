#!/usr/bin/env python3
"""Shelly-logostijl: favicon/app-icoon als wit object met dikke zwarte rand, massieve zwarte
3D-rand rechtsonder, doorkijkgaten en een met de hand geletterde letter (beitelstift).

Subcommando's:
  render   één SVG maken
  sheet    vergelijkingsplaat (16 px, 32 px, vergroot en groot) van meerdere SVG's
  export   complete faviconset (svg, ico, png's; app-iconen op wit) + zip

Voorbeelden:
  python3 logo.py render --letter B --shape tag -o favicon.svg
  python3 logo.py render --letter F --shape square --tilt 0 -o f.svg
  python3 logo.py render --letter B --font ~/fonts/Outfit-800.woff -o b.svg
  python3 logo.py sheet a.svg b.svg c.svg -o ronde1.png --labels "1 Licht" "2 Schuin" "3 Dik"
  python3 logo.py export favicon.svg -o dist/

Vereist: pip install shapely cairosvg pillow fonttools Hershey-Fonts
"""
import argparse, io, math, os, re, sys, zipfile

import numpy as np
from shapely import affinity
from shapely.geometry import Polygon, Point, LineString, box
from shapely.ops import unary_union, polylabel

INK = "#111"
PAPER = "#fff"

# Font Awesome Free 'tag' (CC BY 4.0, https://fontawesome.com/license/free), 512x512, zonder gat.
FA_TAG = "M32.5 96l0 149.5c0 17 6.7 33.3 18.7 45.3l192 192c25 25 65.5 25 90.5 0L483.2 333.3c25-25 25-65.5 0-90.5l-192-192C279.2 38.7 263 32 246 32L96.5 32c-35.3 0-64 28.7-64 64z"


# ---------------------------------------------------------------- vormen

def _bezier_path_to_polygon(d, steps=24):
    """Minimale SVG-pathparser (M, L, H, V, C, Z, absoluut en relatief) naar een Polygon."""
    toks = re.findall(r"[MmLlHhVvCcZz]|-?\d*\.?\d+(?:e-?\d+)?", d)
    pts, cur, start, i, cmd = [], np.zeros(2), np.zeros(2), 0, None
    def num():
        nonlocal i
        v = float(toks[i]); i += 1; return v
    while i < len(toks):
        if re.match(r"[A-Za-z]", toks[i]):
            cmd = toks[i]; i += 1
            if cmd in "Zz":
                cur = start.copy(); continue
        rel = cmd.islower(); c = cmd.upper()
        if c == "M":
            p = np.array([num(), num()]) + (cur if rel else 0); cur = start = p; pts.append(p)
            cmd = "l" if rel else "L"
        elif c == "L":
            p = np.array([num(), num()]) + (cur if rel else 0); cur = p; pts.append(p)
        elif c == "H":
            x = num() + (cur[0] if rel else 0); cur = np.array([x, cur[1]]); pts.append(cur)
        elif c == "V":
            y = num() + (cur[1] if rel else 0); cur = np.array([cur[0], y]); pts.append(cur)
        elif c == "C":
            c1 = np.array([num(), num()]); c2 = np.array([num(), num()]); p = np.array([num(), num()])
            if rel: c1, c2, p = c1 + cur, c2 + cur, p + cur
            for t in np.linspace(0, 1, steps)[1:]:
                pts.append((1-t)**3*cur + 3*(1-t)**2*t*c1 + 3*(1-t)*t**2*c2 + t**3*p)
            cur = p
    return Polygon(pts).buffer(0)


# Material Icons 'savings' (Apache 2.0, https://github.com/google/material-design-icons), 24x24.
MD_SAVINGS = "m19.83 7.5-2.27-2.27c.07-.42.18-.81.32-1.15.08-.18.12-.37.12-.58 0-.83-.67-1.5-1.5-1.5-1.64 0-3.09.79-4 2h-5C4.46 4 2 6.46 2 9.5S4.5 21 4.5 21H10v-2h2v2h5.5l1.68-5.59 2.82-.94V7.5z"


def _subpaths_to_polygons(d, steps=24):
    """SVG-pad met M/L/H/V/C/S/Z (absoluut en relatief) naar een lijst polygonen, één per subpad."""
    toks = re.findall(r"[MmLlHhVvCcSsZz]|-?\d*\.?\d+(?:e-?\d+)?", d)
    polys, pts, cur, start, i, cmd, last_c2 = [], [], np.zeros(2), np.zeros(2), 0, None, None
    def num():
        nonlocal i
        v = float(toks[i]); i += 1; return v
    def close():
        nonlocal pts
        if len(pts) > 2: polys.append(Polygon(pts).buffer(0))
        pts = []
    while i < len(toks):
        if re.match(r"[A-Za-z]", toks[i]):
            cmd = toks[i]; i += 1
            if cmd in "Zz":
                cur = start.copy(); close(); last_c2 = None; continue
        rel = cmd.islower(); c = cmd.upper()
        if c == "M":
            close(); p = np.array([num(), num()]) + (cur if rel else 0); cur = start = p; pts.append(p)
            cmd = "l" if rel else "L"; last_c2 = None
        elif c == "L":
            p = np.array([num(), num()]) + (cur if rel else 0); cur = p; pts.append(p); last_c2 = None
        elif c == "H":
            x = num() + (cur[0] if rel else 0); cur = np.array([x, cur[1]]); pts.append(cur); last_c2 = None
        elif c == "V":
            y = num() + (cur[1] if rel else 0); cur = np.array([cur[0], y]); pts.append(cur); last_c2 = None
        elif c in "CS":
            if c == "C":
                c1 = np.array([num(), num()]) + (cur if rel else 0)
            else:  # S: eerste controlepunt is het gespiegelde vorige
                c1 = 2 * cur - last_c2 if last_c2 is not None else cur.copy()
            c2 = np.array([num(), num()]) + (cur if rel else 0); p = np.array([num(), num()]) + (cur if rel else 0)
            for t in np.linspace(0, 1, steps)[1:]:
                pts.append((1-t)**3*cur + 3*(1-t)**2*t*c1 + 3*(1-t)*t**2*c2 + t**3*p)
            cur = p; last_c2 = c2
    close()
    return polys


def piggy_shape(slot=True):
    """Spaarvarken: Material 'savings' opgeschaald naar 512, met de muntsleuf als doorkijkgat."""
    body = unary_union(_subpaths_to_polygons(MD_SAVINGS))
    minx, miny, maxx, maxy = body.bounds
    k = 400 / max(maxx - minx, maxy - miny)
    body = affinity.scale(body, k, k, origin=(0, 0))
    minx, miny, maxx, maxy = body.bounds
    body = affinity.translate(body, 256 - (minx + maxx) / 2, 256 - (miny + maxy) / 2)
    holes = []
    if slot is True:  # muntsleuf op de rug, achter het oor (het varken kijkt naar rechts)
        holes = [box(150, 140, 246, 164).buffer(10, join_style=1)]
    return body, holes


def _rr(x0, y0, x1, y1, r):
    return box(x0, y0, x1, y1).buffer(-r).buffer(r, join_style=1)


def card_parts(w=400, h=252):
    """Bankpas in eigen coordinaten (0,0)-(w,h): (vlak, zwarte details)."""
    body = _rr(0, 0, w, h, 26)
    chip = _rr(40, 64, 132, 134, 14)
    line = 7
    ink = [chip.difference(chip.buffer(-line)),
           box(40, 99 - line / 2, 72, 99 + line / 2), box(100, 99 - line / 2, 132, 99 + line / 2),
           _rr(70, 64, 102, 134, 6).difference(_rr(70 + line, 64 + line, 102 - line, 134 - line, 2))]
    ink += [box(40 + i * 62, 158, 86 + i * 62, 172).buffer(3, join_style=1) for i in range(4)]  # kaartnummer
    ink += [Point(w - 92, h - 46).buffer(32, 64),                        # 'Mastercard': volle cirkel
            Point(w - 52, h - 46).buffer(32, 64).difference(Point(w - 52, h - 46).buffer(32 - line, 64))]
    return body, unary_union(ink)


def note_parts(kind="wavy", w=330, h=176):
    """Bankbiljet rond (0,0): (vlak, zwarte details). 'wavy' = golvende randen, 'folded' = ezelsoor."""
    line = 7
    if kind == "wavy":
        xs = np.linspace(-w / 2, w / 2, 80)
        wave = lambda x: 8 * np.sin(2 * np.pi * (x + w / 2) / (w / 3))
        top = [(x, -h / 2 + wave(x)) for x in xs]
        bot = [(x, h / 2 + wave(x)) for x in xs[::-1]]
        body = Polygon(top + bot).buffer(6, join_style=1)
        flap = None
    else:
        f = 64
        body = Polygon([(-w/2, -h/2), (w/2 - f, -h/2), (w/2, -h/2 + f), (w/2, h/2), (-w/2, h/2)]).buffer(6, join_style=1)
        flap = Polygon([(w/2 - f, -h/2), (w/2 - f, -h/2 + f), (w/2, -h/2 + f)]).buffer(4, join_style=1)
    ring = Point(0, -18).buffer(40, 64)
    ink = [ring.difference(ring.buffer(-line)),
           Point(-w/2 + 40, -h/2 + 38).buffer(13, 32), Point(-w/2 + 40, h/2 - 38).buffer(13, 32)]
    if flap is not None:
        ink.append(flap.difference(flap.buffer(-line)))
    return body, unary_union(ink)


def coin_parts(r=60):
    line = 7
    body = Point(0, 0).buffer(r, 96)
    inner = Point(0, 0).buffer(r - 16, 96)
    return body, inner.difference(inner.buffer(-line))


def piggy_layers(hole=True, detail=""):
    """Spaarvarken met optionele details: eye (oog), slot (sleuf als zwarte streep), ear (oorlijn),
    coin (munt die half in de sleuf zakt)."""
    d = set(filter(None, detail.split(",")))
    body, holes = piggy_shape(hole and "slot" not in d)
    for h in holes:
        body = body.difference(h)
    line = 12
    ink = []
    if "eye" in d:
        ink.append(Point(338, 214).buffer(15, 48))
    if "slot" in d:
        ink.append(box(160, 146, 240, 146 + line).buffer(line / 2, join_style=1))
    if "ear" in d:
        ink.append(LineString([(312, 178), (330, 150)]).buffer(line / 2, cap_style=1))
    layers = []
    if "coin" in d:
        cb, ci = coin_parts(58)
        cb, ci = (affinity.translate(g, 200, 74) for g in (cb, ci))
        layers.append((cb, [], ci))
    layers.append((body, holes, unary_union(ink) if ink else Polygon()))
    return layers


def make_layers(kind, hole=True, fan="-30,-15,0", pivot="36,282", note="wavy", coins=3, stack=False, detail=""):
    """Lagen van achter naar voor: [(vlak, gaten, zwarte details)]. Gewone vormen hebben één laag."""
    if kind == "piggy":
        return piggy_layers(hole, detail)
    if kind == "money":  # pas vooraan, met daarachter een biljet en munten
        cb, ci = card_parts()
        nb, ni = note_parts(note)
        nb, ni = (affinity.translate(affinity.rotate(g, -16, origin=(0, 0)), 150, -64) for g in (nb, ni))
        parts = [(nb, ni)]
        if stack:  # muntstapel van opzij, van onder naar boven
            for j in reversed(range(coins)):  # bovenste munt achteraan, zodat elke rand zichtbaar blijft
                y = -20 - j * 46
                b = _rr(330, y - 24, 476, y + 24, 23)
                parts.append((b, Polygon()))
        else:
            for x, y in [(300, -74), (384, -50), (448, 14)][:coins]:
                b, i = coin_parts(56)
                parts.append((affinity.translate(b, x, y), affinity.translate(i, x, y)))
        parts.append((cb, ci))
        allb = unary_union([p[0] for p in parts])
        minx, miny, maxx, maxy = allb.bounds
        k = 400 / max(maxx - minx, maxy - miny)
        dx, dy = 256 - (minx + maxx) / 2 * k, 256 - (miny + maxy) / 2 * k
        fit = lambda g: affinity.translate(affinity.scale(g, k, k, origin=(0, 0)), dx, dy)
        return [(fit(b), [], fit(i)) for b, i in parts]
    if kind not in ("card", "cards"):
        body, holes = make_shape(kind, hole)
        return [(body, holes, Polygon())]
    body, ink = card_parts()
    w, h = 400, 252
    if kind == "card":
        parts = [(body, ink)]
    else:  # waaier: per pas 'hoek' of 'hoek/dx/dy', van achter naar voor, gedraaid rond het draaipunt
        px, py = map(float, pivot.split(","))
        parts = []
        for item in fan.split(","):
            a, dx, dy = (list(map(float, item.split("/"))) + [0, 0])[:3]
            parts.append(tuple(affinity.translate(affinity.rotate(g, a, origin=(px, py)), dx, dy)
                               for g in (body, ink)))
    allb = unary_union([p[0] for p in parts])
    minx, miny, maxx, maxy = allb.bounds
    k = 400 / max(maxx - minx, maxy - miny)
    dx, dy = 256 - (minx + maxx) / 2 * k, 256 - (miny + maxy) / 2 * k
    fit = lambda g: affinity.translate(affinity.scale(g, k, k, origin=(0, 0)), dx, dy)
    return [(fit(b), [], fit(i)) for b, i in parts]


def make_shape(kind, hole=True):
    """Geeft (vorm met gaten, lijst gaten) terug in een 512x512-ruimte."""
    if kind == "tag":
        body = _bezier_path_to_polygon(FA_TAG)
        holes = [Point(144, 144).buffer(32, 64)] if hole else []
    elif kind == "square":  # Notion-achtig afgerond vierkant
        body = box(56, 56, 456, 456).buffer(-40).buffer(40, join_style=1)
        holes = []
    elif kind == "circle":
        body = Point(256, 256).buffer(200, 128); holes = []
    elif kind == "piggy":
        body, holes = piggy_shape(hole)
    elif kind == "wallet":  # portemonnee met een sluitlip; de drukknop is het doorkijkgat
        body = box(64, 112, 432, 416).buffer(-44).buffer(44, join_style=1)
        flap = box(256, 180, 468, 340).buffer(-28).buffer(28, join_style=1)
        body = unary_union([body, flap])
        holes = [Point(370, 260).buffer(46, 64)] if hole else []
    elif kind == "safe":  # kluis met scharnieren links, pootjes onder en de draaiknop als gat
        body = box(80, 72, 432, 412).buffer(-40).buffer(40, join_style=1)
        hinges = [box(52, y, 100, y + 64).buffer(-12).buffer(12, join_style=1) for y in (120, 300)]
        feet = [box(x, 380, x + 72, 448).buffer(-12).buffer(12, join_style=1) for x in (112, 328)]
        body = unary_union([body, *hinges, *feet])
        holes = [Point(264, 242).buffer(78, 64)] if hole else []
    elif kind == "bag":  # boodschappentas met hengsel als gat
        body = Polygon([(96, 176), (416, 176), (440, 470), (72, 470)]).buffer(16, join_style=1)
        handle = Point(256, 176).buffer(96, 64).difference(Point(256, 176).buffer(60, 64))
        handle = handle.intersection(box(0, 0, 512, 176))
        body = unary_union([body, handle])
        holes = [Point(256, 176).buffer(60, 64).intersection(box(0, 0, 512, 176))]
    else:
        raise SystemExit(f"onbekende vorm: {kind}")
    for h in holes:
        body = body.difference(h)
    return body, holes


# ---------------------------------------------------------------- letter

def _chaikin(pts, n=3):
    pts = np.asarray(pts, float)
    for _ in range(n):
        if len(pts) < 3: break
        q = 0.75 * pts[:-1] + 0.25 * pts[1:]; r = 0.25 * pts[:-1] + 0.75 * pts[1:]
        pts = np.vstack([pts[0], np.column_stack([q, r]).reshape(-1, 2), pts[-1]])
    return pts


def chisel_letter(ch, nib=0.30, angle=22, tilt=7, overshoot=0.04, font="futural"):
    """Letter als beitelstift: een platte punt (breedte nib x kaphoogte, hoek in graden)
    wordt langs de middellijnen van een enkellijnsfont getrokken; daarna schuin gezet."""
    from HersheyFonts import HersheyFonts
    hf = HersheyFonts(); hf.load_default_font(font)
    strokes = [np.array(s, float) for s in hf.strokes_for_text(ch)]
    if not strokes:
        raise SystemExit(f"letter niet gevonden: {ch}")
    ys = np.concatenate([s[:, 1] for s in strokes]); H = ys.max() - ys.min()
    th = math.radians(angle); v = np.array([math.cos(th), -math.sin(th)]) * H * nib / 2
    parts = []
    for s in strokes:
        s = _chaikin(s) if len(s) > 2 else s
        if overshoot and len(s) >= 2:  # lijnen schieten iets door, zoals met de hand
            d0 = s[0] - s[1]; d1 = s[-1] - s[-2]
            s = np.vstack([s[0] + d0 / (np.linalg.norm(d0) + 1e-9) * H * overshoot, s,
                           s[-1] + d1 / (np.linalg.norm(d1) + 1e-9) * H * overshoot])
        for a, b in zip(s[:-1], s[1:]):
            parts.append(Polygon([a - v, a + v, b + v, b - v]).convex_hull)
    g = unary_union(parts)
    return affinity.skew(g, xs=-tilt, origin="center")


def font_letter(ch, font_path):
    from fontTools.ttLib import TTFont
    from fontTools.pens.recordingPen import RecordingPen
    f = TTFont(os.path.expanduser(font_path)); gs = f.getGlyphSet()
    name = f.getBestCmap()[ord(ch)]; pen = RecordingPen(); gs[name].draw(pen)
    rings, cur = [], []
    for op, args in pen.value:
        if op == "moveTo": cur = [args[0]]
        elif op == "lineTo": cur.append(args[0])
        elif op == "qCurveTo":
            pts = [cur[-1], *args]
            # TrueType: impliciete punten tussen opeenvolgende controlepunten
            ctrl = list(args[:-1]); end = args[-1]; p0 = cur[-1]
            seq = []
            for k, c in enumerate(ctrl):
                nxt = end if k == len(ctrl) - 1 else tuple((np.array(c) + np.array(ctrl[k+1])) / 2)
                seq.append((p0, c, nxt)); p0 = nxt
            for a, c, b in seq:
                for t in np.linspace(0, 1, 10)[1:]:
                    cur.append(tuple((1-t)**2*np.array(a) + 2*(1-t)*t*np.array(c) + t**2*np.array(b)))
        elif op == "curveTo":
            a = np.array(cur[-1]); c1, c2, b = map(np.array, args)
            for t in np.linspace(0, 1, 12)[1:]:
                cur.append(tuple((1-t)**3*a + 3*(1-t)**2*t*c1 + 3*(1-t)*t**2*c2 + t**3*b))
        elif op in ("closePath", "endPath"):
            if len(cur) > 2: rings.append(Polygon(cur).buffer(0))
            cur = []
    # even-odd samenvoegen zodat binnenvormen gaten worden
    g = Polygon()
    for r in rings: g = g.symmetric_difference(r)
    return affinity.scale(g, 1, -1, origin=(0, 0))  # font-y omhoog -> svg-y omlaag


def symbol(ch, tilt=7):
    """Getekende symbolen in plaats van een letter: € (euro) en ↗ (stijgende lijn)."""
    if ch == "€":
        ring = Point(0, 0).buffer(1, 96).difference(Point(0, 0).buffer(0.7, 96))
        ring = ring.difference(Polygon([(0, 0), (2, -1.15), (2, 1.15)]))
        bars = [box(-1.3, y - 0.08, 0.25, y + 0.08) for y in (-0.2, 0.2)]
        g = unary_union([ring, *bars])
    elif ch == "↗":
        pts = [(-1, 0.55), (-0.35, -0.1), (0.05, 0.3), (0.72, -0.37)]
        g = unary_union([LineString(pts).buffer(0.13, cap_style=1, join_style=1),
                         Polygon([(0.38, -0.62), (1, -0.65), (0.97, -0.03)]).buffer(0.04, join_style=1)])
    else:
        return None
    return affinity.skew(g, -tilt, 0, origin=(0, 0))


def place(glyph, center, height):
    b = glyph.bounds; s = height / (b[3] - b[1])
    g = affinity.scale(glyph, s, s, origin=(0, 0)); b = g.bounds
    return affinity.translate(g, center[0] - (b[0] + b[2]) / 2, center[1] - (b[1] + b[3]) / 2)


# ---------------------------------------------------------------- opbouw

def to_path(g):
    d = ""
    for p in getattr(g, "geoms", [g]):
        if p.is_empty or not hasattr(p, "exterior"): continue
        for ring in [p.exterior, *p.interiors]:
            c = list(ring.coords)
            d += "M" + " L".join(f"{x:.1f} {y:.1f}" for x, y in c[:-1]) + "Z"
    return d


def build(letter="B", shape="tag", font=None, outline=18, depth=24, rim=4, letter_size=0.66,
          nib=0.30, angle=22, tilt=7, overshoot=0.04, hole=True, ink=INK, paper=PAPER,
          fan="-30,-15,0", pivot="36,282", note="wavy", coins=3, stack=False, detail=""):
    layers = make_layers(shape, hole, fan, pivot, note, coins, stack, detail)
    paths, backs = [], []
    for i, (body, holes, details) in enumerate(layers):
        solid = Polygon(body.exterior)
        outer = solid.buffer(outline, join_style=1)
        # massieve 3D-rand: de buitenvorm diagonaal naar rechtsonder uitgerekt
        extrude = unary_union([affinity.translate(outer, t, t) for t in np.arange(0, depth + 0.1, 2)])
        back = unary_union([outer, extrude])
        rims = unary_union([h.buffer(rim).difference(h) for h in holes]) if holes else Polygon()
        # doorkijk: het deel van een gat waar ook het gat aan de achterkant ligt
        see = unary_union([h.intersection(affinity.translate(h, depth, depth)) for h in holes]) if holes else Polygon()
        glyph = Polygon()
        if letter and i == len(layers) - 1:
            # letter op het 'zwaartepunt' van de vorm zonder gaten-zone (pole of inaccessibility)
            inner = body.buffer(-outline * 0.5)
            for h in holes: inner = inner.difference(h.buffer(28))
            if not details.is_empty: inner = inner.difference(details.buffer(28))  # oog, sleuf
            if inner.geom_type == "MultiPolygon": inner = max(inner.geoms, key=lambda p: p.area)
            c = polylabel(inner, 1.0); r = inner.exterior.distance(c)
            if shape == "piggy": c, r = Point(222, 300), 92  # midden van de buik, los van oog en sleuf
            glyph = symbol(letter, tilt) or (font_letter(letter, font) if font else chisel_letter(letter, nib, angle, tilt, overshoot))
            glyph = place(glyph, (c.x, c.y), 2 * r * letter_size)
        back, front, ink_front = (g.difference(see) for g in (back, body, unary_union([rims, details, glyph])))
        paths += [(ink, back), (paper, front), (ink, ink_front)]
        backs.append(back)
    pad = 24
    b = unary_union(backs).bounds
    vb = f"{min(0, b[0]) - pad:.0f} {min(0, b[1]) - pad:.0f} " \
         f"{max(512, b[2]) - min(0, b[0]) + 2*pad:.0f} {max(512, b[3]) - min(0, b[1]) + 2*pad:.0f}"
    # vierkant maken
    x, y, w, h = map(float, vb.split()); s = max(w, h)
    vb = f"{x - (s-w)/2:.0f} {y - (s-h)/2:.0f} {s:.0f} {s:.0f}"
    body = "".join(f'<path fill="{c}" fill-rule="evenodd" d="{to_path(g)}"/>' for c, g in paths if not g.is_empty)
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{vb}">{body}</svg>'


# ---------------------------------------------------------------- uitvoer

def png(svg, size):
    import cairosvg
    from PIL import Image
    return Image.open(io.BytesIO(cairosvg.svg2png(bytestring=svg.encode(), output_width=size, output_height=size))).convert("RGBA")


def sheet(svgs, labels, out, bg=(255, 255, 255, 255)):
    from PIL import Image, ImageDraw, ImageFont
    cw, n = 240, len(svgs); cols = min(n, 3); rows = math.ceil(n / cols)
    im = Image.new("RGBA", (cols * cw, rows * 250), bg); d = ImageDraw.Draw(im)
    try: fnt = ImageFont.truetype("DejaVuSans.ttf", 13)
    except OSError: fnt = ImageFont.load_default()
    for i, (svg, lab) in enumerate(zip(svgs, labels)):
        x = (i % cols) * cw + 15; y = (i // cols) * 250 + 10
        im.alpha_composite(png(svg, 16), (x, y)); im.alpha_composite(png(svg, 32), (x + 26, y))
        im.alpha_composite(png(svg, 16).resize((64, 64), Image.NEAREST), (x + 70, y))
        d.text((x, y + 72), lab, fill="black", font=fnt)
        im.alpha_composite(png(svg, 140), (x + 30, y + 92))
    im.save(out)


def app_icon(svg, size, scale=0.8, bg=(255, 255, 255, 255)):
    """App-icoon: het logo op `scale` van de grootte, midden op een ondoorzichtig wit vlak.
    iOS vult een transparant icoon met zwart en rondt de hoeken af; Android maskeert een maskable
    icoon tot een cirkel (veilige zone 80%)."""
    from PIL import Image
    im = Image.new("RGBA", (size, size), bg)
    logo = png(svg, round(size * scale)); o = (size - logo.width) // 2
    im.alpha_composite(logo, (o, o))
    return im.convert("RGB")


def export(svg, outdir):
    os.makedirs(outdir, exist_ok=True)
    open(os.path.join(outdir, "favicon.svg"), "w").write(svg)
    for s in (16, 32, 48):
        png(svg, s).save(os.path.join(outdir, f"favicon-{s}.png"))
    for s in (180, 192, 512):
        app_icon(svg, s).save(os.path.join(outdir, f"favicon-{s}.png"))
        if s != 180: app_icon(svg, s, scale=0.6).save(os.path.join(outdir, f"favicon-maskable-{s}.png"))
    png(svg, 512).save(os.path.join(outdir, "favicon.ico"), sizes=[(16, 16), (32, 32), (48, 48)])
    with zipfile.ZipFile(os.path.join(outdir, "favicon.zip"), "w") as z:
        for f in sorted(os.listdir(outdir)):
            if f != "favicon.zip": z.write(os.path.join(outdir, f), f)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("render")
    r.add_argument("--letter", default="B", help='"" = geen letter, alleen het icoon; € of ↗ = getekend symbool'); r.add_argument("--shape", default="tag", choices=["tag", "square", "circle", "bag", "piggy", "wallet", "card", "cards", "money", "safe"])
    r.add_argument("--font", help="woff/ttf/otf in plaats van de beitelstift-letter")
    r.add_argument("--nib", type=float, default=0.30, help="breedte stiftpunt t.o.v. letterhoogte")
    r.add_argument("--angle", type=float, default=22, help="hoek van de stiftpunt in graden")
    r.add_argument("--tilt", type=float, default=7, help="schuinstand in graden (0 = rechtop)")
    r.add_argument("--overshoot", type=float, default=0.04)
    r.add_argument("--letter-size", type=float, default=0.66)
    r.add_argument("--outline", type=float, default=18); r.add_argument("--depth", type=float, default=24)
    r.add_argument("--fan", default="-30,-15,0", help="cards: per pas hoek of hoek/dx/dy, van achter naar voor")
    r.add_argument("--pivot", default="36,282", help="cards: draaipunt in kaartcoordinaten (pas = 400x252)")
    r.add_argument("--note", default="wavy", choices=["wavy", "folded"], help="money: soort biljet")
    r.add_argument("--coins", type=int, default=3, choices=[0, 1, 2, 3], help="money: aantal munten")
    r.add_argument("--stack", action="store_true", help="money: munten als stapel van opzij")
    r.add_argument("--detail", default="", help="piggy: komma-lijst van eye, slot, ear, coin")
    r.add_argument("--no-hole", action="store_true"); r.add_argument("--ink", default=INK); r.add_argument("--paper", default=PAPER)
    r.add_argument("-o", "--out", required=True)
    s = sub.add_parser("sheet"); s.add_argument("svgs", nargs="+"); s.add_argument("--labels", nargs="*"); s.add_argument("-o", "--out", required=True)
    e = sub.add_parser("export"); e.add_argument("svg"); e.add_argument("-o", "--out", required=True)
    a = ap.parse_args()
    if a.cmd == "render":
        svg = build(a.letter, a.shape, a.font, a.outline, a.depth, letter_size=a.letter_size, nib=a.nib,
                    angle=a.angle, tilt=a.tilt, overshoot=a.overshoot, hole=not a.no_hole, ink=a.ink, paper=a.paper,
                    fan=a.fan, pivot=a.pivot, note=a.note, coins=a.coins, stack=a.stack, detail=a.detail)
        open(a.out, "w").write(svg)
    elif a.cmd == "sheet":
        labels = a.labels or [os.path.basename(p) for p in a.svgs]
        sheet([open(p).read() for p in a.svgs], labels, a.out)
    else:
        export(open(a.svg).read(), a.out)


if __name__ == "__main__":
    main()
