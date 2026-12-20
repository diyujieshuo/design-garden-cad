"""Generate PDF, SVG and layer-separated DXF from one set of drawing calls."""

from math import cos, sin, tau
from xml.sax.saxutils import escape

import ezdxf
from ezdxf.enums import TextEntityAlignment as Anchor
from reportlab.lib.colors import HexColor
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.cidfonts import UnicodeCIDFont
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen.canvas import Canvas

INK, JADE, RUST = "213E3C", "326C5E", "AB502D"
MUTED, LIGHT, WATER = "57746E", "AABEB4", "397888"
LAYERS = {
    "SITE": JADE,
    "GREEN": "80A077",
    "TREE": "668558",
    "PATH": "9E8F7A",
    "WALL": INK,
    "JOINERY": RUST,
    "SEAT": "8C6542",
    "DIM": MUTED,
    "SECTION": RUST,
    "LEVEL": WATER,
    "NOTE": INK,
    "SHEET": INK,
    "VIEWPORT": LIGHT,
}


class Plates:
    def __init__(self, base, title, font=None):
        self.base, self.title = base, title
        self.font = "ProjectFont" if font else "STSong-Light"
        pdfmetrics.registerFont(TTFont(self.font, str(font)) if font else UnicodeCIDFont(self.font))
        self.pdf = Canvas(str(base / "sheets.pdf"), pagesize=(420 * mm, 297 * mm), invariant=True)
        self.pdf.setTitle(title)
        self.pdf.setAuthor("Garden CAD")
        self.doc = ezdxf.new("R2010", units=ezdxf.units.MM)
        self.doc.styles.add("LABEL", font="msyh.ttc")
        for layer, color in LAYERS.items():
            entry = self.doc.layers.add(layer, lineweight=18)
            entry.dxf.true_color = int(color, 16)
        self.doc.layers.get("VIEWPORT").dxf.plot = 0
        self.page = 0
        self.offset = 0

    def begin(self, name, subtitle):
        self.page += 1
        self.svg = [
            '<svg xmlns="http://www.w3.org/2000/svg" width="1260" height="891" '
            'viewBox="0 0 420 297"><rect width="100%" height="100%" fill="white"/>'
        ]
        self.name = name
        d = self.doc
        if self.page == 1:
            d.layouts.rename("Layout1", name)
        else:
            d.layouts.new(name)
        self.sheet = d.layout(name)
        self.sheet.page_setup(size=(420, 297), margins=(0, 0, 0, 0), scale=(1, 1))
        self.sheet.dxf_layout.dxf.plot_type = 5
        self.paper()
        self.rect((8, 8, 412, 289), "SHEET", JADE, 0.35)
        self.line(8, 265, 412, 265, "SHEET", JADE, 0.35)
        self.rect((15, 272, 18, 283), "SHEET", fill=RUST)
        self.text(self.title, 24, 277.6, 6, "l")
        self.text(subtitle, 369, 277.6, 4, "r", JADE)
        self.text("%02d" % self.page, 393, 277.6, 6, color=RUST)
        self.line(8, 27, 412, 27, "SHEET", JADE, 0.32)
        self.text("GARDEN  /  CONCEPT", 15, 17.5, 3.2, "l", JADE)
        self.text("A3   /   420 × 297 mm     /     100%", 405, 17.5, 3, "r")
        self.text("方案阶段     /     标高单位 m    /    模型单位 mm", 215, 17.5, 2.85, color=MUTED)

    def paper(self):
        self.space, self.ox, self.oy, self.factor = self.sheet, 0, 0, 1

    def viewport(self, bounds, frame, scale):
        # bounds in metres, paper frame in mm. Keep a margin for annotations.
        x, y, X, Y = bounds
        a, b, A, B = frame
        self.factor = 1000 / scale
        if (X - x) * self.factor > A - a or (Y - y) * self.factor > B - b:
            raise ValueError(f"{self.name}: view exceeds frame, increase scale denominator")
        cx, cy = (a + A) / 2, (b + B) / 2
        u, v = (x + X) / 2, (y + Y) / 2
        self.offset += (A - a) * scale + 100000
        self.ox, self.oy = cx - u * self.factor, cy - v * self.factor
        self.space = self.doc.modelspace()
        vp = self.sheet.add_viewport(
            center=(cx, cy),
            size=(A - a, B - b),
            view_center_point=(self.offset + 1000 * u, 1000 * v),
            view_height=(B - b) * scale,
            dxfattribs={"layer": "VIEWPORT"},
        )
        vp.dxf.flags |= 16384
        vp.dxf.status = len(self.sheet.query("VIEWPORT"))

    def cad(self, x, y):
        return (x, y) if self.space is self.sheet else (self.offset + x * 1000, y * 1000)

    def pos(self, x, y):
        return self.ox + self.factor * x, self.oy + self.factor * y

    def path(self, pts, layer, color=None, weight=0.2, close=False, fill=None):
        color = color or LAYERS[layer]
        world = [self.cad(x, y) for x, y in pts]
        plotted = [self.pos(x, y) for x, y in pts]
        if fill:
            hatch = self.space.add_hatch(dxfattribs={"layer": layer})
            hatch.set_solid_fill(rgb=tuple(bytes.fromhex(fill)))
            hatch.paths.add_polyline_path(world, is_closed=True)
        lw = min((13, 15, 18, 20, 25, 30, 35, 40, 50, 60), key=lambda v: abs(v - weight * 100))
        self.space.add_lwpolyline(
            world,
            close=close,
            dxfattribs={"layer": layer, "true_color": int(color, 16), "lineweight": lw},
        )
        p = self.pdf.beginPath()
        for i, (x, y) in enumerate(plotted):
            (p.lineTo if i else p.moveTo)(x * mm, y * mm)
        if close:
            p.close()
        self.pdf.setLineWidth(weight * mm)
        self.pdf.setStrokeColor(HexColor("#" + color))
        if fill:
            self.pdf.setFillColor(HexColor("#" + fill))
        self.pdf.drawPath(p, fill=int(bool(fill)), stroke=1)
        points = " ".join(f"{x:.3f},{297-y:.3f}" for x, y in plotted)
        kind = "polygon" if close else "polyline"
        fc = "#" + fill if fill else "none"
        self.svg.append(
            f'<{kind} points="{points}" stroke="#{color}" stroke-width="{weight}" fill="{fc}"/>'
        )

    def rect(self, r, layer, color=None, weight=0.2, fill=None):
        x, y, X, Y = r
        self.path([(x, y), (X, y), (X, Y), (x, Y)], layer, color, weight, True, fill)

    def line(self, x, y, X, Y, layer="DIM", color=None, weight=0.18):
        self.path([(x, y), (X, Y)], layer, color, weight)

    def circle(self, x, y, r, layer, color=None, fill=None):
        self.path(
            [(x + r * cos(tau * i / 36), y + r * sin(tau * i / 36)) for i in range(36)],
            layer,
            color,
            close=True,
            fill=fill,
        )

    def text(self, value, x, y, size=2.9, align="c", color=INK, layer="NOTE", maxwidth=None):
        s = str(value).replace("m²", "平方米") if self.font == "STSong-Light" else str(value)
        if maxwidth:
            size = min(size, maxwidth / max(0.1, pdfmetrics.stringWidth(s, self.font, 1)))
            if size < 1.8:
                raise ValueError(f"Label too long to fit: {s}")
        px, py = self.pos(x, y)
        if self.space is self.sheet:
            layer, height = "SHEET", size * 0.75
        else:
            height = size * 0.75 * 1000 / self.factor
        text = self.space.add_text(
            s,
            height=height,
            dxfattribs={"style": "LABEL", "layer": layer, "true_color": int(color, 16)},
        )
        text.set_placement(
            self.cad(x, y),
            align={"l": Anchor.MIDDLE_LEFT, "r": Anchor.MIDDLE_RIGHT, "c": Anchor.MIDDLE_CENTER}[
                align
            ],
        )
        self.pdf.setFont(self.font, size * mm)
        self.pdf.setFillColor(HexColor("#" + color))
        method = {
            "l": self.pdf.drawString,
            "r": self.pdf.drawRightString,
            "c": self.pdf.drawCentredString,
        }[align]
        method(px * mm, (py - size * 0.35) * mm, s)
        anchor = {"l": "start", "c": "middle", "r": "end"}[align]
        self.svg.append(
            f'<text x="{px:.3f}" y="{297-py+size*.35:.3f}" text-anchor="{anchor}" '
            f'font-size="{size:.2f}" fill="#{color}" font-family="sans-serif">{escape(s)}</text>'
        )

    def finish(self):
        self.pdf.showPage()
        (self.base / (self.name + ".svg")).write_text(
            "\n".join(self.svg + ["</svg>"]), encoding="utf-8"
        )

    def save(self):
        self.pdf.save()
        self.doc.layouts.set_active_layout("01_SITE")
        self.doc.header["$TILEMODE"] = 0
        self.doc.set_modelspace_vport(height=self.offset * 0.8, center=(self.offset * 0.65, 0))
        file = self.base / "garden.dxf"
        self.doc.saveas(file)
        reopened = ezdxf.readfile(file)
        audit = reopened.audit()
        if audit.errors or audit.fixes or len(reopened.layouts) != self.page + 1:
            raise RuntimeError("DXF audit failed")
