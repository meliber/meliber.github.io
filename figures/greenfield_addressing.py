#!/usr/bin/env python3
"""Synthetic SVG figures for the blog post (no real data).

    python3 figures/greenfield_addressing.py   # writes source/images/greenfield-*.svg

Plain Python, no dependencies. Coordinates are in SVG pixels (y down).
"""

from __future__ import annotations

import math
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "source" / "images"
PREFIX = "greenfield-"

# Palette (light background, high contrast).
BG = "#ffffff"
INK = "#1f2933"
MUTED = "#6b7785"
PARCEL = "#2f5fd0"
PARCEL_FILL = "#eef3fd"
HILITE_FILL = "#fff4d6"
STREET = "#1f9e74"
FRONT = "#e09a00"       # frontage ray: first hit is a named street
BLOCK = "#d93a24"       # blocked ray: first hit is another parcel
CHOSEN = "#c8174a"      # chosen frontage edge
SEARCH = "#0b8fb0"      # walk search ray
ADDR = "#f29d1f"        # address point
FONT = "font-family='Inter, Helvetica, Arial, sans-serif'"


class Svg:
    def __init__(self, w: int, h: int):
        self.w, self.h, self.items = w, h, []
        self.items.append(
            "<defs>"
            "<marker id='arr' viewBox='0 0 10 10' refX='9' refY='5' markerWidth='7' "
            "markerHeight='7' orient='auto-start-reverse'>"
            f"<path d='M0,0 L10,5 L0,10 z' fill='{INK}'/></marker>"
            "<marker id='arrS' viewBox='0 0 10 10' refX='9' refY='5' markerWidth='7' "
            "markerHeight='7' orient='auto-start-reverse'>"
            f"<path d='M0,0 L10,5 L0,10 z' fill='{SEARCH}'/></marker>"
            "<marker id='arrF' viewBox='0 0 10 10' refX='9' refY='5' markerWidth='6' "
            "markerHeight='6' orient='auto-start-reverse'>"
            f"<path d='M0,0 L10,5 L0,10 z' fill='{FRONT}'/></marker>"
            "<marker id='arrB' viewBox='0 0 10 10' refX='9' refY='5' markerWidth='6' "
            "markerHeight='6' orient='auto-start-reverse'>"
            f"<path d='M0,0 L10,5 L0,10 z' fill='{BLOCK}'/></marker>"
            "</defs>"
        )
        self.items.append(f"<rect width='{w}' height='{h}' fill='{BG}'/>")

    def poly(self, pts, fill=PARCEL_FILL, stroke=PARCEL, width=1.6, dash=None):
        d = " ".join(f"{x:.1f},{y:.1f}" for x, y in pts)
        da = f" stroke-dasharray='{dash}'" if dash else ""
        self.items.append(f"<polygon points='{d}' fill='{fill}' stroke='{stroke}' "
                          f"stroke-width='{width}' stroke-linejoin='round'{da}/>")

    def line(self, pts, stroke=INK, width=1.5, dash=None, marker=None, cap="round", opacity=1):
        d = " ".join(f"{x:.1f},{y:.1f}" for x, y in pts)
        da = f" stroke-dasharray='{dash}'" if dash else ""
        mk = f" marker-end='url(#{marker})'" if marker else ""
        self.items.append(f"<polyline points='{d}' fill='none' stroke='{stroke}' "
                          f"stroke-width='{width}' stroke-linecap='{cap}' "
                          f"stroke-linejoin='round' opacity='{opacity}'{da}{mk}/>")

    def street(self, pts, name=None, at=None, angle=0, width=26):
        self.line(pts, stroke="#e3efe9", width=width, cap="butt")
        self.line(pts, stroke=STREET, width=3)
        if name:
            x, y = at
            self.text(x, y, name, size=13, fill=STREET, weight="600", angle=angle,
                      anchor="middle")

    def dot(self, x, y, r=4, fill=INK, stroke=None):
        st = f" stroke='{stroke}' stroke-width='1.5'" if stroke else ""
        self.items.append(f"<circle cx='{x:.1f}' cy='{y:.1f}' r='{r}' fill='{fill}'{st}/>")

    def text(self, x, y, s, size=13, fill=INK, anchor="start", weight="400", angle=0,
             italic=False):
        tr = f" transform='rotate({angle} {x:.1f} {y:.1f})'" if angle else ""
        it = " font-style='italic'" if italic else ""
        s = s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
        self.items.append(f"<text x='{x:.1f}' y='{y:.1f}' font-size='{size}' fill='{fill}' "
                          f"text-anchor='{anchor}' font-weight='{weight}' {FONT}{it}{tr}>"
                          f"{s}</text>")

    def address(self, x, y, number, dx=8, dy=-8):
        self.dot(x, y, 6, ADDR, "#ffffff")
        self.text(x + dx, y + dy, str(number), size=14, weight="700")

    def legend(self, x, y, entries):
        for i, (kind, label) in enumerate(entries):
            yy = y + i * 22
            if kind == "front":
                self.line([(x, yy), (x + 30, yy)], FRONT, 2.5)
            elif kind == "block":
                self.line([(x, yy), (x + 30, yy)], BLOCK, 2, "6 4")
            elif kind == "chosen":
                self.line([(x, yy), (x + 30, yy)], CHOSEN, 6)
            elif kind == "search":
                self.line([(x, yy), (x + 30, yy)], SEARCH, 2.5, marker="arrS")
            elif kind == "street":
                self.line([(x, yy), (x + 30, yy)], STREET, 3)
            elif kind == "parcel":
                self.poly([(x, yy - 7), (x + 30, yy - 7), (x + 30, yy + 7), (x, yy + 7)])
            elif kind == "address":
                self.dot(x + 15, yy, 6, ADDR, "#ffffff")
            self.text(x + 40, yy + 4.5, label, size=12.5, fill=INK)

    def save(self, name):
        OUT.mkdir(parents=True, exist_ok=True)
        body = "\n".join(self.items)
        (OUT / (PREFIX + name)).write_text(
            f"<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 {self.w} {self.h}' "
            f"width='{self.w}' height='{self.h}'>\n{body}\n</svg>\n")
        print("wrote", OUT / (PREFIX + name))


def rect(x, y, w, h):
    return [(x, y), (x + w, y), (x + w, y + h), (x, y + h)]


def mid(a, b):
    return ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)


# ---------------------------------------------------------------- figures

def fig_frontage_rays():
    s = Svg(760, 470)
    s.street([(20, 70), (740, 70)], "Maple Street", (640, 52))
    # A row of lots and a rear lot.
    for i, x in enumerate((140, 280, 420)):
        s.poly(rect(x, 110, 140, 160), fill=HILITE_FILL if i == 1 else PARCEL_FILL)
    s.poly(rect(140, 330, 420, 110))
    s.text(350, 395, "rear parcel", size=12, fill=MUTED, anchor="middle", italic=True)
    c = (350, 190)
    s.dot(*c, 3.5, MUTED)
    s.text(358, 206, "centroid", size=11, fill=MUTED)
    # Edges of the middle lot and their rays.
    top, bottom = ((280, 110), (420, 110)), ((280, 270), (420, 270))
    left, right = ((280, 110), (280, 270)), ((420, 110), (420, 270))
    s.line([mid(*top), (350, 72)], FRONT, 2.5, marker="arrF")
    s.line([mid(*left), (262, 190)], BLOCK, 2.2, "5 3", marker="arrB")
    s.line([mid(*right), (438, 190)], BLOCK, 2.2, "5 3", marker="arrB")
    s.line([mid(*bottom), (350, 328)], BLOCK, 2.2, "5 3", marker="arrB")
    s.line(list(top), CHOSEN, 6)
    for p in (mid(*top), mid(*left), mid(*right), mid(*bottom)):
        s.dot(*p, 3.5, INK)
    s.text(362, 96, "first hit: a named street → frontage", size=12.5, fill=FRONT,
           weight="600")
    s.text(450, 182, "first hit: neighbour", size=12, fill=BLOCK)
    s.text(450, 198, "→ blocked", size=12, fill=BLOCK)
    s.text(362, 312, "first hit: rear parcel → blocked", size=12, fill=BLOCK)
    s.text(20, 455, "One ray per edge, from the edge midpoint, perpendicular to the edge, "
                    "away from the centroid (up to 200 m).", size=12, fill=MUTED)
    s.legend(590, 300, [("front", "frontage ray"), ("block", "blocked ray"),
                        ("chosen", "frontage edge")])
    s.save("fig1-frontage-rays.svg")


def fig_edge_normalisation():
    s = Svg(760, 330)
    # A lot whose front follows a curve: many short ring segments.
    def lot(ox):
        # gentle curve: 7 px sag over 180 px (about 9° each way) ...
        front = [(ox + 20 + i * 18, 85 - 7 + 7 * ((i * 18 - 90) / 90) ** 2) for i in range(11)]
        # ... and a 1.5 m leftover piece at the corner (5 px per m)
        tail = (front[-1][0] + 6, front[-1][1] + 4)
        return front + [tail, (ox + 206, 260), (ox + 20, 260)]
    raw = lot(30)
    s.poly(raw)
    for p in raw:
        s.dot(*p, 3.2, PARCEL)
    s.text(140, 300, "survey ring: 14 vertices", size=13, anchor="middle", weight="600")
    s.text(140, 318, "(curved front + a 1.5 m leftover)", size=11.5,
           fill=MUTED, anchor="middle")
    s.line([(300, 165), (420, 165)], INK, 2, marker="arr")
    s.text(360, 150, "merge turns < 10°", size=12, anchor="middle")
    s.text(360, 190, "(< 45° next to a piece < 2 m)", size=11, fill=MUTED, anchor="middle")
    merged = lot(480)
    s.poly(merged)
    front = merged[:12]
    s.line(front, CHOSEN, 5)
    for p in (front[0], merged[12], merged[13]):
        s.dot(*p, 4, INK)
    s.text(590, 60, "edge 0: one front edge", size=12, fill=CHOSEN, anchor="middle",
           weight="600")
    s.text(700, 170, "edge 1", size=12, fill=MUTED)
    s.text(590, 280, "edge 2", size=12, fill=MUTED, anchor="middle")
    s.text(445, 170, "edge 3", size=12, fill=MUTED)
    s.text(590, 318, "normalised: 4 edges", size=13, anchor="middle", weight="600")
    s.save("fig2-edge-normalisation.svg")


def fig_corner_lot():
    s = Svg(760, 430)
    s.street([(90, 60), (740, 60)], "Birch Avenue", (620, 42))
    s.street([(90, 60), (90, 420)], "Cedar Lane", (68, 330), angle=-90)
    lot = rect(125, 95, 130, 230)            # corner lot: short side on Birch
    s.poly(lot, fill=HILITE_FILL)
    s.poly(rect(255, 95, 120, 230))
    s.poly(rect(375, 95, 120, 230))
    s.poly(rect(125, 325, 130, 90))
    s.line([(190, 95), (190, 62)], FRONT, 2.5, marker="arrF")
    s.line([(125, 210), (92, 210)], FRONT, 2.5, marker="arrF")
    s.line([(125, 95), (255, 95)], CHOSEN, 6)
    s.text(190, 120, "13 m", size=13, anchor="middle", weight="700")
    s.text(140, 214, "23 m", size=13, weight="700", angle=-90)
    s.address(190, 210, 2, dx=10, dy=5)
    s.text(270, 360, "Frontages on two streets meeting at ≥ 45°: a corner lot.", size=13, weight="600")
    s.text(270, 380, "Addressed on the street with the SHORTER frontage;", size=13)
    s.text(270, 398, "a run on the other street skips it.", size=13)
    s.text(270, 416, "Here: 2 Birch Avenue; a Cedar Lane run skips it.", size=13, fill=CHOSEN,
           weight="600")
    s.legend(560, 150, [("front", "frontage ray"), ("chosen", "address street edge"),
                        ("address", "address point")])
    s.save("fig3-corner-lot.svg")


def fig_same_street_edges():
    s = Svg(760, 380)
    # (a) the street bends around the lot: edges at ~90°, shortest wins.
    s.street([(40, 60), (300, 60), (300, 330)], None)
    s.poly(rect(170, 95, 95, 140), fill=HILITE_FILL)
    s.line([(217, 95), (217, 62)], FRONT, 2.5, marker="arrF")
    s.line([(265, 165), (298, 165)], FRONT, 2.5, marker="arrF")
    s.line([(170, 95), (265, 95)], CHOSEN, 6)          # 9.5 m: the shorter edge
    s.text(217, 120, "9.5 m", size=12, anchor="middle", weight="700")
    s.text(258, 170, "14 m", size=12, anchor="end", weight="700")
    s.text(170, 285, "(a) street bends around the lot:", size=13, anchor="middle",
           weight="600")
    s.text(170, 303, "edges spread ≥ 45° → the shortest", size=13, anchor="middle")
    s.text(170, 321, "(both edges face the SAME street)", size=11.5, fill=MUTED,
           anchor="middle")
    # (b) a gently curved street; the lot's front is split into two pieces:
    #     piece A parallel to the street, piece B turned 20° away from it.
    s.street([(430, 92), (580, 74), (740, 84)], None)
    a0, a1 = (470, 110), (575, 98)              # parallel to the street there
    b1 = (a1[0] + 70 * math.cos(math.radians(24)), a1[1] + 70 * math.sin(math.radians(24)))
    lot2 = [a0, a1, b1, (b1[0], 250), (a0[0], 250)]
    s.poly(lot2, fill=HILITE_FILL)
    for p0, p1 in ((a0, a1), (a1, b1)):
        m = mid(p0, p1)
        dx, dy = p1[0] - p0[0], p1[1] - p0[1]
        n = math.hypot(dx, dy)
        nx, ny = dy / n, -dx / n                # outward (up)
        s.line([m, (m[0] + nx * 22, m[1] + ny * 22)], FRONT, 2.5, marker="arrF")
    s.line([a0, a1], CHOSEN, 6)
    s.text(522, 130, "A: 0°", size=12, anchor="middle", weight="700")
    s.text(612, 140, "B: 20°", size=12, anchor="middle", weight="700")
    s.text(560, 162, "(angle to the street tangent)", size=11, fill=MUTED, anchor="middle")
    s.text(578, 285, "(b) a curve split into pieces:", size=13, anchor="middle",
           weight="600")
    s.text(578, 303, "edges spread < 45° → the edge most", size=13, anchor="middle")
    s.text(578, 321, "parallel to the street tangent", size=13, anchor="middle")
    s.save("fig4-same-street-edges.svg")


def fig_street_side():
    s = Svg(760, 330)
    pts = [(60, 250), (230, 170), (420, 150), (640, 80)]
    s.street(pts, None, width=18)
    s.line([(640, 80), (700, 61)], STREET, 3, marker="arr")
    s.text(640, 50, "street line direction →", size=11.5, fill=MUTED, anchor="middle")
    a, b = pts[1], pts[2]
    s.line([a, b], INK, 3, marker="arr")
    s.dot(*a, 5, INK)
    s.dot(*b, 5, INK)
    s.text(a[0] - 10, a[1] + 26, "a", size=16, weight="700", italic=True)
    s.text(b[0] + 6, b[1] + 26, "b", size=16, weight="700", italic=True)
    p, q = (330, 75), (350, 255)
    s.line([a, p], MUTED, 1.4, "4 3")
    s.line([a, q], MUTED, 1.4, "4 3")
    s.dot(*p, 6, CHOSEN)
    s.dot(*q, 6, SEARCH)
    s.text(p[0] + 10, p[1] - 4, "p: cross > 0 → LEFT (L)", size=13, fill=CHOSEN, weight="600")
    s.text(q[0] + 10, q[1] + 6, "q: cross < 0 → RIGHT (R)", size=13, fill=SEARCH,
           weight="600")
    s.text(40, 300, "cross = (bx − ax)·(py − ay) − (by − ay)·(px − ax),   "
                    "a→b = the street segment nearest to p", size=13.5)
    s.text(40, 320, "(math y-axis up; the point tested is the midpoint of the "
                    "lot's frontage edge)", size=11.5, fill=MUTED)
    s.save("fig5-street-side.svg")


def fig_walk():
    s = Svg(900, 450)
    s.street([(20, 70), (880, 70)], "Willow Crescent", (790, 52))
    s.street([(470, 70), (470, 280)], "lane", (470, 300), width=16)
    w, top, h = 70, 110, 150                            # 5 px per m: lots 14 m wide
    lots_left = [60 + i * w for i in range(5)]          # 5 lots 60..410
    lots_right = [530 + i * w for i in range(4)]        # after the lane
    nums_left = [3, 7, 11, 15, 19]
    for x in lots_left + lots_right:
        s.poly(rect(x, top, w, h))
    # The lane is wider than a lot: gap 410..530 (lane in the middle).
    cents = [(x + w / 2, top + h / 2) for x in lots_left + lots_right]
    # search rays
    for i in range(len(cents) - 1):
        a, b = cents[i], cents[i + 1]
        end = (b[0] - w / 2 - 1, a[1]) if i != 4 else (b[0] - w / 2 - 1, a[1])
        s.line([a, end], SEARCH, 2.2, marker="arrS")
    for x in lots_left + lots_right:
        s.line([(x + 3, top), (x + w - 3, top)], CHOSEN, 5)
    numbers = nums_left + [31, 35, 39, 43]
    for (cx, cy), n in zip(cents, numbers):
        s.address(cx, cy + 24, n, dx=-9, dy=26)
    # annotations
    s.text(235, 295, "shares an edge → + 4 (default increment)", size=13.5, anchor="middle",
           weight="600")
    s.text(235, 314, "3 → 7 → 11 → 15 → 19", size=13, anchor="middle", fill=MUTED)
    f0, f1 = (lots_left[-1] + w / 2, top), (lots_right[0] + w / 2, top)
    s.line([(f0[0], 92), (f1[0], 92)], INK, 1.3, marker="arr")
    s.line([(f1[0], 92), (f0[0], 92)], INK, 1.3, marker="arr")
    s.text(480, 88, "D = 38 m", size=13, weight="700")          # right of the lane line
    s.text(700, 300, "no shared edge (lane) → 19 + D × c", size=13.5, anchor="middle",
           weight="600")
    s.text(700, 319, "c = 4 / d = 4 / 14 m = 0.286 per m", size=13, anchor="middle",
           fill=MUTED)
    s.text(700, 338, "38 × 0.286 = 10.9 → 29.9 → round up, odd → 31", size=13, anchor="middle",
           fill=MUTED)
    s.text(20, 437, "d = distance between the frontage midpoints of the first two "
                    "adjacent lots (here 14 m). Search ray: centroid, along the street "
                    "tangent.", size=11.5, fill=MUTED)
    s.legend(30, 360, [("search", "search ray"), ("chosen", "frontage edge"),
                       ("address", "address point")])
    s.save("fig6-walk.svg")


def fig_opposite_side():
    s = Svg(900, 360)
    x0, x1, y = 60, 860, 180
    s.street([(x0 - 30, y), (x1 + 20, y)], None, width=20)
    sc = (x1 - x0) / 120  # 0..120 m
    X = lambda m: x0 + m * sc  # noqa: E731
    for m in range(0, 121, 20):
        s.line([(X(m), y + 14), (X(m), y + 20)], MUTED, 1)
        s.text(X(m), y + 34, f"{m} m", size=11, fill=MUTED, anchor="middle")
    s.text(x1 + 4, y + 50, "measure along the street →", size=11.5, fill=MUTED, anchor="end")
    odd = [(5, 3), (17, 7), (29, 11), (41, 15), (53, 19), (65, 23), (77, 27), (89, 31),
           (101, 35), (113, 39)]
    for m, n in odd:
        s.line([(X(m), 92), (X(m), y)], MUTED, 1, "2 3")
        s.address(X(m), 92, n, dx=-6, dy=-12)
    s.text(x0 - 30, 60, "reference side (walked first): odd", size=13, weight="600")
    even = [(8, 4, "seed"), (20, 8, ""), (32, 12, ""), (44, 16, ""), (56, 20, ""),
            (82, 28, "jump"), (96, 32, "")]
    for m, n, note in even:
        s.line([(X(m), y), (X(m), 268)], MUTED, 1, "2 3")
        s.address(X(m), 268, n, dx=-8, dy=28)
        if note == "jump":
            s.text(X(m) - 12, 252, "22–26 skipped:", size=12, fill=CHOSEN, weight="600",
                   anchor="end")
            s.text(X(m) - 12, 267, "odd 27 is behind", size=12, fill=CHOSEN, weight="600",
                   anchor="end")
    s.text(x0 - 30, 330, "this side, by measure: the smallest even number above the "
                         "previous one AND above every odd number behind it,", size=12.5)
    s.text(x0 - 30, 348, "and below every odd number ahead of it.", size=12.5)
    s.save("fig7-opposite-side.svg")


def fig_workflow():
    s = Svg(900, 300)
    labels = ["seed lot,\nnumber, street", "scope?\n(spatial filter)",
              "seed frontage\n→ street?, side", "replace?\n(if addressed)", "direction?",
              "other side\naddressed?"]
    bw, step = 108, 122
    boxes = [(15 + i * step, bw, label) for i, label in enumerate(labels)]
    boxes.append((745, 140, "plan →\nconfirm?\n→ write"))
    for x, w, label in boxes:
        s.items.append(f"<rect x='{x}' y='60' width='{w}' height='70' rx='10' "
                       f"fill='{PARCEL_FILL}' stroke='{PARCEL}' stroke-width='1.6'/>")
        n = label.count("\n") + 1
        for i, part in enumerate(label.split("\n")):
            s.text(x + w / 2, 99 - (n - 1) * 8.5 + i * 17, part, size=12, anchor="middle")
    for (x, w, _), (nx, _, _) in zip(boxes, boxes[1:]):
        s.line([(x + w, 95), (nx, 95)], INK, 1.5, marker="arr")
    cx = boxes[5][0] + bw / 2
    s.text(cx, 170, "no → WALK lot to lot", size=12.5, anchor="middle", fill=SEARCH,
           weight="600")
    s.text(cx, 190, "yes → number by MEASURE", size=12.5, anchor="middle", fill=CHOSEN,
           weight="600")
    s.text(20, 240, "Every lot on the way: frontage rays → parcel rules (area, run street, "
                    "several streets, same-street edges).", size=12.5)
    s.text(20, 262, "Rules cannot decide → ask the user. Unanswered → stop, nothing written.",
           size=12.5)
    s.text(20, 284, "street? only if the seed faces several streets; replace? only if this "
                    "side already has addresses.", size=12.5, fill=MUTED)
    s.save("fig0-workflow.svg")


if __name__ == "__main__":
    fig_workflow()
    fig_frontage_rays()
    fig_edge_normalisation()
    fig_corner_lot()
    fig_same_street_edges()
    fig_street_side()
    fig_walk()
    fig_opposite_side()
