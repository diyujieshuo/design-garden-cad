"""One-storey, orthogonal pavilion geometry. All lengths are in metres."""

from collections import defaultdict
from math import hypot, isfinite

EPS = 1e-7
OUTER, INNER = 0.20, 0.12


def check(ok, reason):
    if not ok:
        raise ValueError(reason)


def number(n):
    check(type(n) in (int, float) and isfinite(n), f"Invalid number: {n!r}")
    return n


def label(s):
    check(
        isinstance(s, str)
        and 0 < len(s.strip()) <= 24
        and s.isprintable()
        and "%%" not in s
        and "\\" not in s,
        f"Invalid drawing label: {s!r}",
    )
    return s


def box(x, y, w, h):
    for n in (x, y, w, h):
        number(n)
    check(w > 0 and h > 0, "Dimensions must be positive")
    return x, y, round(x + w, 7), round(y + h, 7)


def contains(a, b):
    return a[0] <= b[0] + EPS and a[1] <= b[1] + EPS and a[2] >= b[2] - EPS and a[3] >= b[3] - EPS


def overlaps(a, b):
    return min(a[2], b[2]) > max(a[0], b[0]) + EPS and min(a[3], b[3]) > max(a[1], b[1]) + EPS


def area(a):
    return (a[2] - a[0]) * (a[3] - a[1])


def union_area(rects):
    """Exact sweep for a union of axis-aligned rectangles, including intersections."""
    xs = sorted({x for a, _, b, _ in rects for x in (a, b)})
    total = 0.0
    for left, right in zip(xs, xs[1:]):
        top = -float("inf")
        for y, Y in sorted((y, Y) for x, y, X, Y in rects if x < right and X > left):
            total += (right - left) * max(0, Y - max(y, top))
            top = max(top, Y)
    return total


def furniture(x, y, n):
    yield "table", box(x - n * 0.175, y - 0.4, n * 0.35, 0.8)
    for i in range(n // 2):
        u = x + (i - (n // 2 - 1) / 2) * 0.7
        for sign in (-1, 1):
            yield "chair", box(u - 0.22, y + sign * 0.75 - 0.22, 0.44, 0.44)


def edges(rects):
    # Split coincident edges at every junction before classifying openings.
    groups = defaultdict(list)
    for name, (x, y, X, Y) in rects.items():
        for axis, pos, a, b in [("H", y, x, X), ("H", Y, x, X), ("V", x, y, Y), ("V", X, y, Y)]:
            groups[axis, pos].append((a, b, name))
    for (axis, pos), spans in groups.items():
        pts = sorted({c for a, b, _ in spans for c in (a, b)})
        for a, b in zip(pts, pts[1:]):
            names = tuple(n for u, v, n in spans if u <= a and v >= b)
            if names:
                yield axis, pos, a, b, names


def wall_box(axis, pos, a, b, limit):
    lo, hi = (
        (0, OUTER)
        if pos == 0
        else (limit - OUTER, limit) if pos == limit else (pos - INNER / 2, pos + INNER / 2)
    )
    return (a, lo, b, hi) if axis == "H" else (lo, a, hi, b)


def divide_walls(rooms, openings, w, h):
    spans = list(edges(rooms))
    holes, doors = defaultdict(list), defaultdict(set)
    entrance = set()
    for axis, x, y, length, kind in openings:
        for n in (x, y, length):
            number(n)
        check(
            kind in ("door", "window") and axis in ("H", "V") and length > 0,
            "Expected an H/V door or window with positive width",
        )
        p, start = (y, x) if axis == "H" else (x, y)
        end = start + length
        hits = [
            e
            for e in spans
            if e[0] == axis
            and abs(e[1] - p) < EPS
            and e[2] + 0.12 <= start + EPS
            and end <= e[3] - 0.12 + EPS
        ]
        check(len(hits) == 1, f"Opening off wall or too close to junction: {axis, x, y}")
        e = hits[0]
        holes[e].append((start, end, kind))
        names = e[-1]
        if kind == "door":
            if len(names) == 1:
                entrance.add(names[0])
            else:
                u, v = names
                doors[u].add(v)
                doors[v].add(u)
    check(entrance, "No exterior door")
    queue = list(entrance)
    while queue:
        for v in doors[queue.pop()] - entrance:
            queue.append(v)
            entrance.add(v)
    check(entrance == set(rooms), f"Unreachable rooms: {sorted(set(rooms)-entrance)}")
    walls = []
    clear = []
    for edge in spans:
        axis, pos, start, end, _ = edge
        limit = h if axis == "H" else w
        for a, b, kind in sorted(holes[edge]):
            check(a >= start - EPS, "Overlapping openings")
            if a > start + EPS:
                walls.append(("wall", wall_box(axis, pos, start, a, limit)))
            walls.append((kind, wall_box(axis, pos, a, b, limit)))
            if kind == "door":
                clear.append(
                    (a, pos - 0.9, b, pos + 0.9) if axis == "H" else (pos - 0.9, a, pos + 0.9, b)
                )
            start = b
        if start < end:
            walls.append(("wall", wall_box(axis, pos, start, end, limit)))
    return walls, clear


def solve(p):
    label(p["title"])
    site = box(0, 0, *p["site"])
    house = box(*p["building"])
    check(contains(site, house), "Building outside site")
    _, _, w, h = p["building"]
    check(0 < number(p["section_x"]) < w, "Section outside building")
    for key in ("site", "floor", "views"):
        s = p["scales"][key]
        check(type(s) is int and s > 0, f"Invalid scale: {key}")
    lev = p["levels"]
    water, grade, floor, eaves, ridge = [
        number(lev[k]) for k in ("water", "grade", "floor", "eaves", "ridge")
    ]
    check(
        water <= grade <= floor and 2.4 <= eaves < ridge,
        "Expected water <= grade <= floor and 2.4 <= eaves < ridge",
    )
    sitework = []
    for kind, *coords in p["landscape"]:
        r = box(*coords)
        check(
            kind in ("deck", "path", "other") and contains(site, r) and not overlaps(house, r),
            f"Invalid sitework: {r}",
        )
        sitework.append((kind, r))
    hard = [house] + [r for _, r in sitework]
    for species, x, y, radius in p["trees"]:
        label(species)
        check(
            number(radius) > 0 and 0 <= number(x) <= site[2] and 0 <= number(y) <= site[3],
            "Invalid tree location or radius",
        )
        for a, b, A, B in hard:
            dist = hypot(max(a - x, 0, x - A), max(b - y, 0, y - B))
            check(dist + EPS >= radius, f"Tree conflict: {species} at {x, y}")
    rooms, net = {}, {}
    for name, *coords in p["rooms"]:
        a, b, A, B = r = box(*coords)
        check(
            label(name) not in rooms and contains((0, 0, w, h), r),
            f"Duplicate room or outside building: {name}",
        )
        check(not any(overlaps(r, v) for v in rooms.values()), f"Room overlap: {name}")
        rooms[name] = r
        q = (
            a + (OUTER if a == 0 else INNER / 2),
            b + (OUTER if b == 0 else INNER / 2),
            A - (OUTER if A == w else INNER / 2),
            B - (OUTER if B == h else INNER / 2),
        )
        check(q[2] > q[0] and q[3] > q[1], f"No room interior: {name}")
        net[name] = q
    check(abs(sum(map(area, rooms.values())) - w * h) < EPS, "Rooms leave uncovered floor space")
    walls, clear = divide_walls(rooms, p["openings"], w, h)
    seats = dict.fromkeys(rooms, 0)
    groups, pieces = [], []
    for x, y, n in p["tables"]:
        check(type(n) is int and n in (2, 4, 6, 8), "Tables seat 2, 4, 6 or 8")
        footprint = box(number(x) - n * 0.175, number(y) - 0.97, n * 0.35, 1.94)
        room = next((k for k, r in net.items() if contains(r, footprint)), None)
        check(
            room and not any(overlaps(footprint, r) for r in groups + clear),
            f"Table or chair conflict with wall, table or door at {x, y}",
        )
        groups.append(footprint)
        pieces.extend(furniture(x, y, n))
        seats[room] += n
    unpaved = area(site) - union_area(hard)
    values = dict(
        site_m2=area(site),
        building_m2=w * h,
        net_m2=sum(map(area, net.values())),
        coverage_pct=100 * w * h / area(site),
        green_estimate_m2=unpaved,
        green_estimate_pct=100 * unpaved / area(site),
        seats=sum(seats.values()),
        floor_above_water=floor - water,
        eaves=eaves,
        ridge=ridge,
    )
    criteria = {
        "seats": ("seats", "eq"),
        "max_coverage_pct": ("coverage_pct", "max"),
        "min_green_pct": ("green_estimate_pct", "min"),
        "max_eaves": ("eaves", "max"),
        "min_floor_above_water": ("floor_above_water", "min"),
        "min_building_m2": ("building_m2", "min"),
        "max_building_m2": ("building_m2", "max"),
    }
    for k, v in p.get("targets", {}).items():
        check(k in criteria, f"Unknown target: {k}")
        field, mode = criteria[k]
        diff = values[field] - number(v)
        check(
            {"eq": abs(diff) <= EPS, "min": diff >= -EPS, "max": diff <= EPS}[mode],
            f"Failed {k} = {v}, measured {values[field]:.3f}",
        )
    report = {k: round(v, 3) for k, v in values.items()}
    report["rooms"] = {k: {"net_m2": round(area(q), 3), "seats": seats[k]} for k, q in net.items()}
    return report, rooms, walls, pieces, sitework
