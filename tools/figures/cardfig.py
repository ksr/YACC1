# Author: Claude (Anthropic) for Ken Rother's YACC1 project, 2026

"""The drawing style of the cards' "how it works" pages: one set of colours, one font, and the few shapes the figures
are made of (boxes, wires with arrows, chips, memory-map bars, timing waveforms, legends).

Every figure is a plain SVG written by hand from these helpers: no drawing program, so no saved paths, user names or
editor metadata end up in a file. Each figure sits on its own white sheet with a thin border, so it reads the same on
the site's light and dark themes.

Colours. Signals are lines, areas are boxes, and no area uses a signal's hue:
  signals   address = blue, data = green, control and selects = red
  areas     a palette named by colour: teal, yellow, violet, orange, pink, brown, grey, and "off" (white with a
            grey edge: another card, or nothing). Memory is teal and ROM yellow wherever a card has them.
A card's script gives its own areas names once, with name_areas(ram="teal", rom="yellow", ...); after that a name
and its colour are the same key everywhere: boxes, legends, tables and the tinted render. On a KiCad render (a dark
green board) each area is outlined in a brighter shade of its colour (RENDER).
"""
from xml.sax.saxutils import escape

FONT = "Helvetica, Arial, sans-serif"
MONO = "Menlo, Consolas, monospace"
PAPER, INK, MUTED, RULE = "#ffffff", "#1f2328", "#57606a", "#d0d7de"

# signal colours: wires and the bus groups
ADDR, DATA, CTRL = "#2563eb", "#15803d", "#dc2626"

# area colours: (stroke, fill) for boxes, map blocks and table swatches
AREA = {
    "teal":   ("#0f766e", "#ccfbf1"),
    "yellow": ("#a16207", "#fef08a"),
    "violet": ("#6d28d9", "#ede9fe"),
    "orange": ("#c2410c", "#ffedd5"),
    "pink":   ("#be185d", "#fce7f3"),
    "brown":  ("#78350f", "#eedfd0"),
    "grey":   ("#4b5563", "#f3f4f6"),
    "lime":   ("#4d7c0f", "#ecfccb"),
    "off":    ("#6b7280", "#ffffff"),
}
# the same colours outlined on a render of the board
RENDER = {"teal": "#2dd4bf", "yellow": "#facc15", "violet": "#a78bfa", "orange": "#fb923c", "pink": "#f472b6",
          "brown": "#e7c9a9", "grey": "#e5e7eb", "lime": "#a3e635", "off": "#ffffff"}


def name_areas(**names):
    """Give a card's areas their colours: name_areas(ram="teal", rom="yellow"). Each name becomes a key of AREA and
    RENDER, so one name means one colour in every picture of the page."""
    for n, c in names.items():
        AREA[n], RENDER[n] = AREA[c], RENDER[c]


def swatch(kind):
    """The HTML swatch for a page's table: the area's fill with its edge, as in the pictures."""
    s, f = AREA[kind]
    return ('<span style="display:inline-block;width:1.2em;height:1.2em;background:%s;border:3px solid %s;'
            'border-radius:3px"></span>' % (f, s))


class Figure:
    def __init__(self, w, h, title):
        self.w, self.h, self.title, self.parts, self.markers = w, h, title, [], set()

    # -- output -------------------------------------------------------------------------------------------------
    def svg(self):
        defs = "".join(
            '<marker id="arr-%s" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="11" markerHeight="11" '
            'markerUnits="userSpaceOnUse" orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z" fill="%s"/></marker>' % (c[1:], c)
            for c in sorted(self.markers))
        return ('<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" viewBox="0 0 %d %d" '
                'font-family="%s" font-size="14" role="img" aria-label="%s">\n<title>%s</title>\n<defs>%s</defs>\n'
                '<rect x="0.5" y="0.5" width="%d" height="%d" rx="10" fill="%s" stroke="%s"/>\n%s\n</svg>\n' % (
                    self.w, self.h, self.w, self.h, FONT, escape(self.title, {'"': "&quot;"}), escape(self.title),
                    defs, self.w - 1, self.h - 1, PAPER, RULE, "\n".join(self.parts)))

    def save(self, path):
        with open(path, "w", encoding="utf-8") as f: f.write(self.svg())

    # -- primitives ---------------------------------------------------------------------------------------------
    def raw(self, s): self.parts.append(s)

    def text(self, x, y, s, size=14, color=INK, anchor="start", weight="normal", mono=False, italic=False, rotate=None):
        tr = ' transform="rotate(%g %g %g)"' % (rotate, x, y) if rotate else ""
        self.parts.append('<text x="%g" y="%g" font-size="%g" fill="%s" text-anchor="%s" font-weight="%s"%s%s%s>%s</text>' % (
            x, y, size, color, anchor, weight, ' font-family="%s"' % MONO if mono else "",
            ' font-style="italic"' if italic else "", tr, escape(s)))

    def lines(self, x, y, rows, size=14, gap=None, **kw):
        """Several lines of text, one under the other; a row given as (text, dict) carries its own options."""
        gap = gap or size * 1.3
        for i, r in enumerate(rows):
            t, o = (r, {}) if isinstance(r, str) else r
            self.text(x, y + i * gap, t, size=size, **{**kw, **o})

    def rect(self, x, y, w, h, stroke=INK, fill="none", sw=1.5, rx=6, dash=None, opacity=None):
        self.parts.append('<rect x="%g" y="%g" width="%g" height="%g" rx="%g" fill="%s" stroke="%s" stroke-width="%g"%s%s/>' % (
            x, y, w, h, rx, fill, stroke, sw, ' stroke-dasharray="%s"' % dash if dash else "",
            ' fill-opacity="%g"' % opacity if opacity is not None else ""))

    def area(self, x, y, w, h, kind, sw=1.5, rx=6, dash=None):
        s, f = AREA[kind]
        self.rect(x, y, w, h, stroke=s, fill=f, sw=sw, rx=rx, dash=dash)

    def path(self, d, color=INK, sw=2, arrow=None, dash=None, fill="none"):
        """arrow: None, 'end', 'start' or 'both'."""
        m = ""
        if arrow:
            self.markers.add(color)
            if arrow in ("end", "both"): m += ' marker-end="url(#arr-%s)"' % color[1:]
            if arrow in ("start", "both"): m += ' marker-start="url(#arr-%s)"' % color[1:]
        self.parts.append('<path d="%s" fill="%s" stroke="%s" stroke-width="%g" stroke-linejoin="round"%s%s/>' % (
            d, fill, color, sw, ' stroke-dasharray="%s"' % dash if dash else "", m))

    def wire(self, pts, color=INK, sw=2, arrow="end", dash=None):
        self.path("M" + " L".join("%g,%g" % p for p in pts), color, sw, arrow, dash)

    def dot(self, x, y, color=INK, r=3.5):
        self.parts.append('<circle cx="%g" cy="%g" r="%g" fill="%s"/>' % (x, y, r, color))

    def circle(self, x, y, r, stroke=INK, fill=PAPER, sw=1.5):
        self.parts.append('<circle cx="%g" cy="%g" r="%g" fill="%s" stroke="%s" stroke-width="%g"/>' % (x, y, r, fill, stroke, sw))

    # -- composite shapes ---------------------------------------------------------------------------------------
    def chip(self, x, y, w, h, kind, ref, part, role=None, size=14):
        """A chip or a group of parts: reference and part number in bold, its job under them."""
        self.area(x, y, w, h, kind)
        s = AREA[kind][0]
        cx = x + w / 2
        rows = [ref] + ([part] if part else [])
        top = y + h / 2 - (len(rows) + (1 if role else 0) - 1) * size * 0.62 + size * 0.35
        for i, r in enumerate(rows):
            self.text(cx, top + i * size * 1.2, r, size=size, anchor="middle", weight="bold" if i == 0 else "normal",
                      color=INK if i == 0 else s)
        if role:
            self.text(cx, top + len(rows) * size * 1.2, role, size=size - 2, anchor="middle", color=MUTED, italic=True)

    def badge(self, x, y, n, color=INK, r=13):
        """A numbered circle (the steps of a sequence)."""
        self.circle(x, y, r, stroke=color, fill=color)
        self.text(x, y + 5, str(n), size=14, anchor="middle", color=PAPER, weight="bold")

    def legend(self, x, y, items, size=13, step=None):
        """items: (kind, label) with kind an AREA key, or ('wire', colour, label)."""
        cx = x
        for it in items:
            if it[0] == "wire":
                _, c, label = it
                self.wire([(cx, y - 4), (cx + 26, y - 4)], c, 3, arrow=None)
                cx += 32
            else:
                k, label = it
                self.area(cx, y - 13, 22, 16, k, rx=3)
                cx += 28
            self.text(cx, y, label, size=size)
            cx += step or (len(label) * size * 0.55 + 22)

    def title_block(self, title, sub=None, x=24, y=34):
        self.text(x, y, title, size=19, weight="bold")
        if sub: self.text(x, y + 22, sub, size=13, color=MUTED)


# -- timing diagrams ----------------------------------------------------------------------------------------------
class Timing:
    """A waveform drawing: signals as rows, time in steps across (clock periods, or microcode steps).

    A row is drawn from a list of (step-from, step-to, level) pieces; level is 1, 0, 'bus' (a value on the lines,
    drawn as the usual crossed band), 'z' (nobody drives it) or 'x' (not yet valid)."""

    def __init__(self, fig, x0, y0, step_w, row_h=46, name_w=170):
        self.f, self.x0, self.y0, self.sw, self.rh, self.nw = fig, x0, y0, step_w, row_h, name_w
        self.row = 0
        self.used = set()       # the shapes drawn so far: the key shows only these

    def X(self, t): return self.x0 + self.nw + t * self.sw

    def steps(self, n, labels, y_top, y_bot):
        f = self.f
        for i in range(n + 1):
            f.path("M%g,%g L%g,%g" % (self.X(i), y_top, self.X(i), y_bot), RULE, 1, dash="4 4")
        for i, l in enumerate(labels):
            f.text((self.X(i) + self.X(i + 1)) / 2, y_top - 8, l, size=13, anchor="middle", color=MUTED, weight="bold")

    def key(self, x, y):
        """The key to the waveform shapes, in one line: only the shapes the picture uses (call it after the rows)."""
        f, e = self.f, 6
        if "bus" in self.used:
            f.path("M%g,%g L%g,%g L%g,%g L%g,%g L%g,%g L%g,%g Z" % (x, y, x + e, y - 9, x + 40 - e, y - 9, x + 40, y,
                                                             x + 40 - e, y + 9, x + e, y + 9), INK, 1.8)
            f.text(x + 48, y + 5, "a value on the lines", size=12)
            x += 200
        if "x" in self.used:
            f.path("M%g,%g L%g,%g L%g,%g L%g,%g L%g,%g L%g,%g Z" % (x, y, x + e, y - 9, x + 40 - e, y - 9, x + 40, y,
                                                             x + 40 - e, y + 9, x + e, y + 9), INK, 1.8, fill="#e5e7eb")
            f.text(x + 48, y + 5, "changing: not valid yet", size=12)
            x += 220
        if "z" in self.used:
            f.path("M%g,%g L%g,%g" % (x, y, x + 40, y), MUTED, 1.6, dash="5 4")
            f.text(x + 48, y + 5, "nobody drives the lines", size=12)
            x += 220
        if self.used & {0, 1}:
            f.path("M%g,%g L%g,%g L%g,%g L%g,%g" % (x, y - 9, x + 14, y - 9, x + 14, y + 9, x + 40, y + 9), CTRL, 2)
            f.text(x + 48, y + 5, "a line, high or low", size=12)

    def signal(self, name, pieces, color=INK, note=None, label_color=None):
        f = self.f
        y = self.y0 + self.row * self.rh
        hi, lo = y + 6, y + self.rh - 16
        mid = (hi + lo) / 2
        f.text(self.x0, mid + 5, name, size=14, color=label_color or color, weight="bold", mono=True)
        e = 6       # the slope of an edge, in pixels
        for a, b, lv in pieces:
            self.used.add(lv)
            xa, xb = self.X(a), self.X(b)
            if lv in (0, 1):
                yy = hi if lv == 1 else lo
                f.path("M%g,%g L%g,%g" % (xa, yy, xb, yy), color, 2.2, arrow=None)
            elif lv == "z":
                f.path("M%g,%g L%g,%g" % (xa, mid, xb, mid), MUTED, 1.6, arrow=None, dash="5 4")
            else:
                fill = {"bus": "none", "x": "#e5e7eb"}[lv]
                f.path("M%g,%g L%g,%g L%g,%g L%g,%g L%g,%g L%g,%g Z" % (
                    xa, mid, xa + e, hi, xb - e, hi, xb, mid, xb - e, lo, xa + e, lo), color, 2.2, fill=fill)
        # the vertical edges between level pieces
        for (a, b, lv), (a2, b2, lv2) in zip(pieces, pieces[1:]):
            if lv in (0, 1) and lv2 in (0, 1) and lv != lv2:
                f.path("M%g,%g L%g,%g" % (self.X(b), hi, self.X(b), lo), color, 2.2, arrow=None)
        if note:
            t, at = note
            f.text(self.X(at), lo + 14, t, size=12, color=MUTED, italic=True)
        self.row += 1
        return y, hi, lo
