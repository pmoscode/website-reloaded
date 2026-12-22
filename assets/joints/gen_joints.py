"""Erzeugt die Verbindungsprofile der Kategorien als CSS-Masken: `task joints`.

Jedes Profil ist ein Kantenverlauf über eine Teilung (Breite w, Tiefe 20), beginnend und endend
auf Höhe y0. --jw = Gesamtbreite, --jn = Zahl der Teilungen darin. Er wird zu einer durchgehenden Form aneinandergereiht – keine Kacheln, denn an
Kachelgrenzen zeigen Browser (vor allem Safari) feine Haarlinien.
"""
import math
import sys
from urllib.parse import quote

MIN_WIDTH = 900  # so breit (in Einheiten) muss die Form mindestens sein, damit sie jede Karte füllt
STROKE = 3       # Linienstärke in Pixeln, unabhängig von der Tiefe (non-scaling-stroke)
PAD = 2          # Luft über und unter der Linie, damit am Rand nichts abgeschnitten wird

STEPS = [8, 16, 4, 12, 20, 12, 4, 16, 8, 20, 4, 12]  # Pixelkante: Höhe je Spalte, 6 breit

PROFILES = {
    # Schwalbenschwanz
    "wood": dict(w=60, y0=0, edge="h16l-7 20h42l-7-20h16"),
    # Fingerzinken
    "laser": dict(w=22, y0=0, edge="h5.5v20h11v-20h5.5"),
    # Druckbahnen: Kontur plus zwei Innenwände
    "print": dict(w=44, y0=2, edge="c9 0 13 14 22 14s13-14 22-14", walls=(0, 5.5, 11), height=34),
    # Platinenkante mit Halblöchern
    "hardware": dict(w=30, y0=13, edge="h8a7 7 0 0 1 14 0h8"),
    # Pixelkante
    "computer": dict(w=6 * len(STEPS), y0=STEPS[0], join="miter",
                     edge="".join(f"h6v{b - a}" for a, b in zip(STEPS, STEPS[1:] + STEPS[:1]))),
    # Ohne eigenes Profil: gerade Linie
    "folder": dict(w=20, y0=0, edge="h20"),
}


def uri(w, h, body, y=0):
    svg = (f"<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 {y} {w} {h}' "
           f"preserveAspectRatio='none'>{body}</svg>")
    return 'url("data:image/svg+xml,' + quote(svg, safe=" ='/:,.-") + '")'


rows = ["/* Verbindungsprofile, erzeugt von assets/joints/gen_joints.py (task joints) – Maße bei 20 px Tiefe */"]
for name, p in PROFILES.items():
    n = math.ceil(MIN_WIDTH / p["w"]) | 1  # ungerade: in der Mitte sitzt immer ein ganzes Element
    w, y0, edge = p["w"] * n, p["y0"], p["edge"] * n
    height = p.get("height", 20) + 2 * PAD
    up = f"<path d='M0 0V{y0}{edge}V0Z'/>"
    lo = f"<path d='M0 20V{y0}{edge}V20Z'/>"
    lines = "".join(f"M0 {y0 + o}{edge}" for o in p.get("walls", (0,)))
    line = (f"<path d='{lines}' fill='none' stroke='#000' stroke-width='{STROKE}' "
            f"stroke-linejoin='{p.get('join', 'round')}' vector-effect='non-scaling-stroke'/>")
    rows.append(f".j-{name} {{ --jw: {w}; --jn: {n}; --jlh: {height / 20}; --j-up: {uri(w, 20, up)}; "
                f"--j-lo: {uri(w, 20, lo)}; --j-ln: {uri(w, height, line, -PAD)}; }}")

with open(sys.argv[1], "w") as f:
    f.write("\n".join(rows) + "\n")
