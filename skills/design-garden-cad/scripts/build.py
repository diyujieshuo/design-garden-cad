"""Generate an anonymous concept package for one rectangular pavilion."""

import argparse
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from geometry import check, solve
from plot import Plates, INK, JADE, RUST, MUTED, LIGHT, WATER


def walls_3d(walls, eaves):
    for kind, r in walls:
        if kind == "wall":
            yield "wall", r, 0, eaves
        else:
            yield "lintel", r, 2.35, eaves
            if kind == "window":
                yield "sill", r, 0, 0.54


def model(file, p, walls, pieces, sitework):
    """OBJ metres, Y up. Place site north along negative Z."""
    u, v, w, h = p["building"]
    lev = p["levels"]
    e, r = lev["eaves"], lev["ridge"]
    ground = lev["grade"] - lev["floor"]
    lines = ["# Garden pavilion | metres | finished floor at Y=0"]
    counter = 0

    def solid(name, verts, faces):
        nonlocal counter
        lines.append("g " + name)
        lines.extend(f"v {x:.5f} {z:.5f} {-y:.5f}" for x, y, z in verts)
        for f in faces:
            lines.append("f " + " ".join(str(counter + i + 1) for i in f))
        counter += len(verts)

    def block(name, rect, z, Z):
        a, b, A, B = rect
        verts = [(x, y, level) for level in (z, Z) for x, y in ((a, b), (A, b), (A, B), (a, B))]
        solid(
            name,
            verts,
            [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)],
        )

    W, H = p["site"]
    block("terrain", (-u, -v, W - u, H - v), ground - 0.1, ground)
    for k, (x, y, X, Y) in sitework:
        block(k, (x - u, y - v, X - u, Y - v), ground, ground + 0.025)
    block("base", (0, 0, w, h), min(ground, -0.02), 0)
    for part in walls_3d(walls, e):
        block(*part)
    for k, (x, y, X, Y) in pieces:
        height = 0.74 if k == "table" else 0.45
        block(k, (x, y, X, Y), height - 0.055, height)
        for a in (x + 0.055, X - 0.095):
            for b in (y + 0.055, Y - 0.095):
                block("leg", (a, b, a + 0.04, b + 0.04), 0, height - 0.055)
    verts = [(x, y, z) for x in (0, w) for y, z in ((0, e), (h, e), (h / 2, r))]
    solid("roof", verts, [(2, 1, 0), (3, 4, 5), (0, 1, 4, 3), (1, 2, 5, 4), (2, 0, 3, 5)])
    file.write_text("\n".join(lines) + "\n", encoding="ascii")


def dimensions(d, W, H):
    s = 1 / d.factor
    for x in (0, W):
        d.line(x, -s, x, -10 * s)
        d.line(x - s, -9 * s, x + s, -7 * s)
    d.line(0, -8 * s, W, -8 * s)
    d.text(f"{W*1000:.0f}", W / 2, -5 * s, 2.8, color=MUTED, layer="DIM")
    for y in (0, H):
        d.line(-s, y, -10 * s, y)
        d.line(-9 * s, y - s, -7 * s, y + s)
    d.line(-8 * s, 0, -8 * s, H)
    d.text(f"{H*1000:.0f}", -10 * s, H / 2, 2.8, "r", MUTED, "DIM")


def sidebar(d, caption, rows):
    d.paper()
    check(len(rows) <= 16, "Split the schedule across sheets for more than 16 rows")
    d.line(301, 34, 301, 258, color=LIGHT)
    d.text(caption, 308, 248, 4.2, "l", JADE)
    for i, (name, val) in enumerate(rows):
        y = 234 - 12 * i
        d.line(308, y + 5.9, 404, y + 5.9, color=LIGHT)
        d.text(name, 309, y, 3, "l", MUTED, maxwidth=43)
        d.text(val, 403, y, 3.05, "r", INK, maxwidth=48)


def plot(p, data, base, font):
    a, rooms, walls, pieces, sitework = data
    W, H = p["site"]
    x, y, w, h = p["building"]
    sc = p["scales"]
    lev = p["levels"]
    d = Plates(base, p["title"], font)
    d.begin("01_SITE", f"总平面与指标    /    1:{sc['site']}")
    d.viewport((0, 0, W, H), (43, 55, 285, 240), sc["site"])
    d.rect((0, 0, W, H), "SITE", fill="EAF1E4")
    for kind, b in sitework:
        d.rect(b, "PATH", fill={"deck": "E9CEAB", "path": "FCF9EF", "other": "DEDCD8"}[kind])
    d.rect((x, y, x + w, y + h), "WALL", weight=0.4, fill="B1C6BF")
    d.line(x, y + h / 2, x + w, y + h / 2, "WALL")
    d.text("1F", x + w / 2, y + h * 0.74, 3.6)
    for species, u, v, r in p["trees"]:
        d.circle(u, v, r, "TREE", fill="B7D3AD")
        d.circle(u, v, r * 0.14, "TREE", fill=JADE)
        d.text(species, u, v - r - 0.7, 2.7, color=JADE)
    d.text(f"南侧水面   {lev['water']:.3f} m", W / 2, -16 / d.factor, 3.3, color=WATER)
    for axis, ox, oy, length, kind in p["openings"]:
        if kind != "door" or axis != "H" or oy not in (0, h):
            continue
        mid = x + ox + length / 2
        up = 1 if oy == h else -1
        d.path(
            [(mid, y + oy), (mid - 0.42, y + oy + up * 0.86), (mid + 0.42, y + oy + up * 0.86)],
            "JOINERY",
            RUST,
            close=True,
            fill=RUST,
        )
    dimensions(d, W, H)
    sidebar(
        d,
        "01   场地与建筑",
        [
            ("用地面积", f"{a['site_m2']:.2f} m²"),
            ("建筑面积", f"{a['building_m2']:.2f} m²"),
            ("建筑密度", f"{a['coverage_pct']:.2f}%"),
            ("估算绿地率", f"{a['green_estimate_pct']:.2f}%"),
            ("室内席位", a["seats"]),
            ("保留乔木", f"{len(p['trees'])} 株"),
            ("室外地坪", f"{lev['grade']:.3f} m"),
            ("室内地坪", f"{lev['floor']:.3f} m"),
            ("室内高于水面", f"{a['floor_above_water']:.3f} m"),
        ],
    )
    d.text("绿地按用地扣除建筑和全部非绿地并集估算。", 308, 109, 2.8, "l")
    d.text("未录入的非绿地会导致估算偏高。", 308, 101, 2.8, "l")
    d.text("三角形标记南北侧出入口。", 308, 93, 2.8, "l", RUST)
    d.text("N", 277, 252, 4)
    d.path([(277, 248), (274.7, 240), (277, 241.5), (279.3, 240)], "SHEET", close=True, fill=JADE)
    for i, (tag, c) in enumerate(
        [("绿地", "EAF1E4"), ("步道", "FCF9EF"), ("木平台", "E9CEAB"), ("建筑", "B1C6BF")]
    ):
        q = 309 + 22 * i
        d.rect((q, 73, q + 4, 77), "SHEET", fill=c)
        d.text(tag, q + 6, 75, 2.85, "l")
    d.finish()
    d.begin("02_PLAN", f"一层平面与家具    /    1:{sc['floor']}")
    d.viewport((0, 0, w, h), (44, 58, 284, 233), sc["floor"])
    for kind, b in walls:
        if kind == "wall":
            d.rect(b, "WALL", fill=INK)
        elif kind == "window":
            d.rect(b, "JOINERY", WATER, fill="DDEFF0")
        else:
            u, v, U, V = b
            d.line(u, v, U, V, "JOINERY", RUST, 0.32)
    for k, b in pieces:
        d.rect(b, "SEAT", fill="EBD4B6" if k == "table" else "FAF3E9")
    for name, (u, v, U, V) in rooms.items():
        d.text(
            name, (u + U) / 2, V - 5.3 / d.factor, 2.95, color=JADE, maxwidth=(U - u) * d.factor - 4
        )
    cx = p["section_x"]
    for y0, sign in [(h, 1), (0, -1)]:
        Y = y0 + 3 * sign / d.factor
        d.line(cx, y0, cx, Y, "SECTION", RUST, 0.4)
        d.line(cx, Y, cx - 3 / d.factor, Y, "SECTION", RUST, 0.4)
        d.text("1", cx - 5 / d.factor, Y, 3, color=RUST)
    dimensions(d, w, h)
    sidebar(
        d,
        "02   净面积与席位",
        [(n, f"{q['net_m2']:.2f} m²   /   {q['seats']} 席") for n, q in a["rooms"].items()]
        + [("合计", f"{a['net_m2']:.2f} m²   /   {a['seats']} 席")],
    )
    d.text("蓝线为窗，棕线为门洞。门扇与设备需深化。", 308, 39, 2.67, "l", MUTED)
    d.text("1—1   向西看", 146, 37, 3, color=RUST)
    d.finish()
    d.begin("03_VIEWS", f"南立面与剖面    /    1:{sc['views']}")
    e, r = lev["eaves"], lev["ridge"]
    grade = lev["grade"] - lev["floor"]
    d.viewport((0, grade, w, r), (31, 163, 276, 243), sc["views"])
    d.rect((0, 0, w, e), "WALL", fill="F3EEE3")
    d.rect((0, e, w, r), "WALL", fill="B8C6C1")
    count = max(1, min(250, round(w / 0.26)))
    for i in range(1, count):
        d.line(w * i / count, e, w * i / count, r, "WALL", "77928C", 0.15)
    d.line(0, e, w, e, "WALL", weight=0.54)
    d.line(0, r, w, r, "WALL", weight=0.52)
    for k, (u, v, U, V) in walls:
        if k != "wall" and v == 0 and V < 0.3:
            d.rect((u, 0 if k == "door" else 0.54, U, 2.35), "JOINERY", WATER, fill="DAEBED")
            divisions = max(1, round((U - u) / 1.1))
            for i in range(1, divisions):
                pos = u + i * (U - u) / divisions
                d.line(pos, 0 if k == "door" else 0.54, pos, 2.35, "JOINERY", WATER, 0.27)
    d.line(-0.8, grade, w + 0.8, grade, "SITE", weight=0.35)
    d.paper()
    d.text("南立面    /    SOUTH", 19, 251, 3.6, "l", JADE)
    d.line(18, 145, 288, 145, color=LIGHT)
    d.text("1—1 剖面    /    SECTION", 19, 135, 3.6, "l", JADE)
    d.viewport((0, grade, h, r), (30, 43, 275, 124), sc["views"])
    d.path([(0, e), (h / 2, r), (h, e), (0, e)], "WALL", weight=0.45)
    d.path([(0, e - 0.12), (h / 2, r - 0.12), (h, e - 0.12)], "WALL", weight=0.25)
    d.line(-0.8, grade, h + min(0.8, 5 / d.factor), grade, "SITE", weight=0.35)
    d.line(0, 0, h, 0, "WALL", weight=0.55)
    for kind, (u, v, U, V) in walls:
        if kind == "window" and u <= cx < U:
            d.line((v + V) / 2, 0.54, (v + V) / 2, 2.35, "JOINERY", WATER, 0.30)
    for _, (u, v, U, V), z, Z in walls_3d(walls, e):
        if u <= cx < U:
            d.rect((v, z, V, Z), "WALL", fill=INK)
    for kind, (u, v, U, V) in pieces:
        if u <= cx < U:
            top = 0.74 if kind == "table" else 0.45
            d.rect((v, top - 0.055, V, top), "SEAT", fill="DED0B8")
            for pos in (v + 0.07, V - 0.07):
                d.line(pos, 0, pos, top - 0.055, "SEAT", weight=0.45)
    for z, txt in ((0, "±0.000"), (e, f"+{e:.3f}"), (r, f"+{r:.3f}")):
        d.line(h, z, h + 6 / d.factor, z, "LEVEL")
        d.text(txt, h + 7 / d.factor, z, 2.85, "l", WATER)
    sidebar(
        d,
        "03   标高关系",
        [
            ("檐口高度", f"{e:.3f} m"),
            ("屋脊高度", f"{r:.3f} m"),
            ("室外相对标高", f"{grade:.3f} m"),
            ("剖面位置", f"X = {cx:.2f} m"),
        ],
    )
    d.text("坡屋顶沿东西向起脊。剖面只画切到的构件。", 308, 175, 2.77, "l")
    d.text("构造、结构和排水细部需另行设计。", 308, 166, 2.77, "l")
    d.finish()
    d.save()


def run():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("project", type=Path)
    cli.add_argument("output", type=Path, help="A new directory")
    cli.add_argument("--font", type=Path, help="Licensed Chinese TrueType font for PDF embedding")
    args = cli.parse_args()
    try:
        p = json.loads(args.project.read_text(encoding="utf-8-sig"))
        data = solve(p)
        out = args.output.resolve()
        check(not out.exists(), "Choose a new output directory to avoid overwriting work")
        out.parent.mkdir(parents=True, exist_ok=True)
        with TemporaryDirectory(dir=out.parent) as temp:
            path = Path(temp) / "result"
            path.mkdir()
            plot(p, data, path, args.font)
            model(path / "garden.obj", p, *data[2:])
            content = json.dumps(data[0], ensure_ascii=False, indent=2, allow_nan=False)
            (path / "metrics.json").write_text(content + "\n", encoding="utf-8")
            path.rename(out)
            print(content)
    except (ValueError, KeyError, TypeError, OSError) as exc:
        cli.error(str(exc))


if __name__ == "__main__":
    run()
