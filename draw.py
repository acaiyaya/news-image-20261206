"""Draw and audit the Sunday broadsheet from CONTENT.md using Pillow."""

from dataclasses import dataclass
from datetime import date, datetime
from functools import lru_cache
from hashlib import sha256
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


ROOT = Path(__file__).resolve().parent
SIZE = 1024
CANVAS = (0, 0, SIZE, SIZE)
PAPER = "#f9f4e9"
INK = "#182d34"
MUTED = "#435658"
RULE = "#c6beb0"
RED = "#9e3629"
RUST = "#bb4d34"
GOLD = "#eabc68"
SAND = "#e3c99e"
OCEAN = "#bdd9d3"
TEAL = "#306760"
NIGHT = "#203f45"
WHITE = "#fffbf3"
SKY = "#e0e9e1"
FONT_DIR = Path("/usr/share/fonts/truetype/liberation")
FONTS = {
    "display": "LiberationSerif-Bold.ttf",
    "serif": "LiberationSerif-Regular.ttf",
    "bold": "LiberationSans-Bold.ttf",
    "sans": "LiberationSans-Regular.ttf",
    "mono": "LiberationMono-Bold.ttf",
}
EDITION = date(2026, 12, 6)
MAP_LABELS = {
    "Strait of Hormuz": (631, 889),
    "Riyadh": (575, 885),
    "Eastern China": (789, 873),
    "Balochistan": (599, 827),
    "Washington DC": (301, 879),
    "London": (436, 827),
    "Brasília": (388, 903),
    "Gaza": (513, 873),
    "Tokyo": (853, 849),
    "Hanoi": (761, 901),
    "Ottawa": (304, 848),
    "Paris": (447, 855),
    "Kyiv": (534, 827),
    "Addis Ababa": (551, 904),
    "Pyongyang": (700, 827),
}

# Simplified outlines drawn for this edition, in geographic degrees.
CONTINENTS = (
    ((-168, 65), (-156, 72), (-134, 72), (-121, 78), (-96, 73), (-82, 76), (-59, 66),
     (-55, 52), (-69, 45), (-80, 31), (-81, 23), (-93, 19), (-88, 15), (-80, 9),
     (-84, 9), (-95, 16), (-107, 23), (-117, 32), (-124, 48), (-135, 57), (-154, 58),
     (-162, 54), (-168, 59)),
    ((-81, 9), (-72, 12), (-61, 9), (-50, 3), (-35, -6), (-38, -16), (-48, -28),
     (-54, -37), (-66, -55), (-73, -50), (-73, -35), (-71, -21), (-80, -7)),
    ((-73, 77), (-62, 83), (-31, 82), (-21, 74), (-27, 62), (-44, 60), (-54, 67)),
    ((-10, 36), (-9, 44), (2, 46), (10, 54), (20, 55), (13, 61), (22, 71), (31, 70),
     (38, 62), (48, 69), (59, 69), (75, 74), (96, 77), (116, 74), (128, 71),
     (152, 76), (175, 69), (179, 65), (162, 60), (161, 55), (151, 58), (143, 49),
     (133, 42), (127, 34), (122, 40), (121, 31), (110, 21), (106, 11), (102, 5),
     (105, 1), (100, 2), (94, 16), (90, 22), (84, 21), (77, 8), (72, 20), (65, 25),
     (58, 25), (54, 16), (44, 13), (39, 21), (34, 29), (36, 36), (31, 41), (24, 40),
     (18, 45), (15, 38), (11, 44), (2, 41), (-2, 36)),
    ((-17, 15), (-11, 28), (-5, 35), (9, 36), (20, 32), (31, 31), (37, 23),
     (43, 12), (51, 11), (44, -2), (39, -8), (32, -26), (20, -35), (15, -31),
     (11, -17), (9, -3), (3, 5), (-11, 6)),
    ((112, -22), (116, -15), (127, -14), (137, -11), (142, -18), (146, -16),
     (154, -26), (151, -35), (144, -39), (135, -34), (127, -33), (115, -35)),
    ((46, -13), (50, -16), (48, -25), (44, -24), (44, -19)),
    ((-8, 50), (-6, 58), (-3, 58), (1, 53), (0, 50)),
    ((130, 32), (138, 37), (141, 44), (145, 43), (142, 39), (137, 34)),
    ((95, 5), (102, 0), (112, -6), (121, -8), (127, -8), (130, -10), (112, -8),
     (102, -5)),
    ((127, -1), (138, -2), (151, -9), (143, -10), (133, -5)),
    ((166, -45), (174, -38), (178, -37), (176, -42), (168, -47)),
    ((-179, -65), (-155, -72), (-124, -72), (-92, -72), (-63, -63), (-54, -65),
     (-49, -72), (-15, -72), (20, -70), (52, -66), (93, -67), (131, -66),
     (165, -72), (179, -69), (179, -79), (-179, -79)),
)


@dataclass(frozen=True)
class TextBox:
    value: str
    bounds: tuple[int, int, int, int]
    panel: tuple[int, int, int, int]


def inside(outer, inner):
    return (
        outer[0] <= inner[0] <= inner[2] <= outer[2]
        and outer[1] <= inner[1] <= inner[3] <= outer[3]
    )


def intersects(a, b):
    return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]


@lru_cache(maxsize=None)
def font(face, size):
    return ImageFont.truetype(
        str(FONT_DIR / FONTS[face]), size, layout_engine=ImageFont.Layout.BASIC
    )


def word_wrap(value, width, measure):
    words = value.split(" ")
    rows = [words[0]]
    for word in words[1:]:
        candidate = f"{rows[-1]} {word}"
        if measure(candidate) > width:
            rows.append(word)
        else:
            rows[-1] = candidate
    return rows


class Page:
    def __init__(self):
        self.image = Image.new("RGB", (SIZE, SIZE), PAPER)
        self.draw = ImageDraw.Draw(self.image)
        self.boxes = []
        self.rendered = []

    def text(
        self, panel, value, face, size, *, fill=INK, minimum=None, lines=1, align="left", gap=2
    ):
        """Fit complete copy in a panel or fail with that panel in the error."""
        assert inside(CANVAS, panel) and "\n" not in value and value.strip(), (panel, value)
        left, top, right, bottom = panel
        width = right - left
        for point_size in range(size, (size if minimum is None else minimum) - 1, -1):
            family = font(face, point_size)

            def measure(line):
                x0, _, x1, _ = self.draw.textbbox((0, 0), line, font=family, anchor="lt")
                return x1 - x0

            rows = word_wrap(value, width, measure) if lines > 1 else [value]
            extents = [self.draw.textbbox((0, 0), row, font=family, anchor="lt") for row in rows]
            heights = [y1 - y0 for _, y0, _, y1 in extents]
            if (
                len(rows) <= lines
                and all(x1 - x0 <= width for x0, _, x1, _ in extents)
                and sum(heights) + gap * (len(rows) - 1) <= bottom - top
            ):
                break
        else:
            raise AssertionError(f"Text does not fit {panel}: {value!r}")

        assert " ".join(rows) == value, rows
        y = top
        for row, (x0, y0, x1, _), height in zip(rows, extents, heights, strict=True):
            offset = width - (x1 - x0)
            x = {"left": left, "center": left + offset // 2, "right": left + offset}[align]
            origin = (x - x0, y - y0)
            bounds = self.draw.textbbox(origin, row, font=family, anchor="lt")
            self.draw.text(origin, row, font=family, fill=fill, anchor="lt")
            self.boxes.append(TextBox(row, bounds, panel))
            y += height + gap
        self.rendered.append(value)

    def audit(self, expected):
        for index, box in enumerate(self.boxes):
            assert inside(CANVAS, box.panel), box
            assert inside(box.panel, box.bounds), box
            for other in self.boxes[:index]:
                assert not intersects(box.bounds, other.bounds), (box, other)
        missing = set(expected) - set(self.rendered)
        assert not missing, sorted(missing)

    def rule(self, x0, y, x1, color=RULE, width=1):
        self.draw.line((x0, y, x1, y), fill=color, width=width)


def table(markdown, heading, columns):
    section = markdown.split(f"\n## {heading}\n", 1)[1].split("\n## ", 1)[0]
    rows = [line.strip("|").strip().split(" | ") for line in section.splitlines() if line.startswith("|")]
    body = rows[2:]
    assert all(len(row) == columns and all(row) for row in body), heading
    return body


class Scene:
    """A small drawing surface using the same coordinate grid for each illustration."""

    def __init__(self, page, bounds):
        self.page = page
        self.bounds = bounds
        width, height = bounds[2] - bounds[0], bounds[3] - bounds[1]
        self.image = Image.new("RGB", (width, height), PAPER)
        self.draw = ImageDraw.Draw(self.image)
        self.sx = (width - 1) / 100
        self.sy = (height - 1) / 48
        self.labels = []

    def point(self, x, y):
        return (round(x * self.sx), round(y * self.sy))

    def poly(self, fill, *points):
        self.draw.polygon([self.point(*point) for point in points], fill=fill)

    def line(self, fill, *points, width=1):
        self.draw.line(
            [self.point(*point) for point in points], fill=fill, width=max(1, round(width * self.sy))
        )

    def rect(self, fill, x0, y0, x1, y1):
        self.draw.rectangle((self.point(x0, y0), self.point(x1, y1)), fill=fill)

    def oval(self, fill, x0, y0, x1, y1):
        self.draw.ellipse((self.point(x0, y0), self.point(x1, y1)), fill=fill)

    def text(self, value, bounds, color, size=10):
        x0, y0 = self.point(*bounds[:2])
        x1, y1 = self.point(*bounds[2:])
        x, y = self.bounds[:2]
        self.labels.append((value, (x + x0, y + y0, x + x1, y + y1), color, size))

    def paste(self):
        self.page.image.paste(self.image, self.bounds[:2])
        for value, panel, color, size in self.labels:
            self.page.text(panel, value, "mono", size, minimum=6, fill=color, align="center")


def hormuz(s):
    s.rect(OCEAN, 0, 0, 100, 48)
    s.poly(TEAL, (0, 0), (50, 0), (42, 5), (29, 9), (22, 16), (11, 16), (0, 22))
    s.poly("#81aaa0", (0, 0), (45, 0), (30, 5), (24, 11), (12, 11), (0, 17))
    s.poly(TEAL, (100, 25), (91, 24), (83, 31), (81, 38), (65, 41), (58, 48), (100, 48))
    s.poly("#81aaa0", (100, 32), (91, 30), (85, 40), (69, 45), (64, 48), (100, 48))
    for x, y, length in [(5, 28, 15), (12, 41, 16), (33, 31, 9), (37, 43, 8),
                         (62, 24, 11), (71, 29, 7), (84, 14, 12), (65, 5, 13)]:
        s.line(WHITE, (x, y), (x + length, y))
    s.poly(INK, (24, 13), (32, 13), (35, 5), (39, 6), (41, 13), (48, 15),
           (53, 11), (58, 11), (56, 15), (70, 17), (77, 20), (71, 23),
           (55, 22), (43, 30), (36, 29), (41, 23), (31, 22), (25, 18))
    s.poly(WHITE, (52, 16), (60, 17), (65, 19), (53, 18), (48, 17))
    s.line(WHITE, (43, 42), (52, 40), (58, 39))
    s.line(WHITE, (48, 45), (57, 42), (62, 40))
    s.poly(RUST, (52, 37), (71, 34), (68, 39), (57, 41))
    s.poly(INK, (57, 36), (60, 33), (65, 33), (67, 35))
    s.line(INK, (63, 34), (63, 31), width=1)


def riyadh(s):
    s.rect(SAND, 0, 0, 100, 48)
    s.oval(GOLD, 71, 4, 88, 21)
    s.rect(NIGHT, 0, 39, 100, 48)
    for x, y, w in [(3, 32, 11), (15, 28, 8), (41, 35, 7), (57, 30, 13), (72, 35, 12), (88, 32, 9)]:
        s.rect(NIGHT, x, y, x + w, 45)
    s.poly(NIGHT, (24, 42), (27, 17), (29, 13), (31, 21), (35, 21), (37, 13), (40, 18), (42, 42))
    s.poly(NIGHT, (47, 40), (52, 18), (56, 40))
    s.oval(GOLD, 50, 20, 54, 24)
    s.line(WHITE, (7, 29), (17, 19), (31, 12), (54, 7), width=2)
    s.line(RUST, (81, 8), (64, 8), width=2)
    s.poly(RUST, (59, 8), (66, 5), (64, 8), (66, 11))
    s.line(RUST, (54, 3), (54, 12))
    s.line(RUST, (50, 8), (58, 8))


def tunnel(s):
    s.rect(SAND, 0, 0, 100, 48)
    s.poly("#9a9b85", (0, 39), (22, 11), (30, 6), (64, 6), (100, 35), (100, 48), (0, 48))
    s.oval(TEAL, 28, 9, 74, 57)
    s.rect(TEAL, 28, 31, 74, 48)
    s.oval(INK, 34, 15, 68, 49)
    s.rect(INK, 34, 33, 68, 47)
    s.poly("#65736a", (1, 48), (41, 35), (60, 35), (99, 48))
    s.line(WHITE, (43, 46), (47, 42), width=2)
    s.oval("#788074", 49, 14, 63, 24)
    s.oval("#788074", 57, 7, 72, 17)
    s.poly(RUST, (48, 41), (44, 34), (48, 26), (52, 30), (56, 19), (61, 28),
           (61, 33), (65, 30), (67, 37), (62, 41))
    s.poly(GOLD, (52, 40), (51, 35), (55, 30), (57, 34), (61, 32), (62, 37), (60, 40))


def mine(s):
    s.rect("#eddbba", 0, 0, 100, 48)
    s.oval(GOLD, 72, 5, 85, 18)
    s.poly(SAND, (0, 29), (16, 24), (29, 11), (47, 23), (65, 19), (81, 29), (100, 22), (100, 48), (0, 48))
    s.poly("#ae8b63", (0, 38), (41, 35), (71, 30), (100, 35), (100, 48), (0, 48))
    s.rect(WHITE, 13, 28, 32, 40)
    s.poly(TEAL, (11, 29), (19, 23), (29, 23), (34, 29))
    s.rect(INK, 20, 33, 25, 40)
    s.line(INK, (48, 38), (55, 18), (65, 18), (72, 37), width=2)
    s.line(INK, (43, 20), (79, 20), width=2)
    s.line(TEAL, (43, 40), (95, 40))
    s.line(TEAL, (43, 44), (95, 44))
    for x in range(43, 96, 10):
        s.line(INK, (x, 36), (x, 48))


def podium(s):
    s.rect(SKY, 0, 0, 100, 48)
    s.rect(WHITE, 12, 7, 44, 30)
    for y in range(7, 30, 5):
        s.rect(RUST, 12, y, 44, y + 2)
    s.rect(TEAL, 12, 7, 27, 20)
    for x in (15, 20, 24):
        for y in (10, 15, 18):
            s.oval(WHITE, x, y, x + 1, y + 1)
    s.line(INK, (11, 6), (11, 45))
    s.oval(SAND, 59, 6, 72, 17)
    s.poly(TEAL, (51, 29), (54, 21), (62, 16), (71, 17), (78, 22), (80, 29))
    s.poly(WHITE, (61, 18), (69, 18), (66, 28))
    s.poly(INK, (46, 27), (86, 27), (80, 46), (52, 46))
    s.oval(GOLD, 61, 31, 71, 41)
    s.line(INK, (57, 26), (53, 19), (50, 18), width=2)


def lula(s):
    s.rect(SKY, 0, 0, 100, 48)
    s.rect(TEAL, 10, 9, 57, 40)
    s.poly(GOLD, (14, 24), (34, 12), (53, 24), (34, 37))
    s.oval(NIGHT, 26, 17, 42, 31)
    s.line(WHITE, (27, 22), (34, 23), (39, 25), (41, 27))
    s.oval(WHITE, 65, 10, 93, 39)
    s.rect(RUST, 75, 16, 82, 33)
    s.rect(RUST, 70, 21, 87, 28)


def gaza(s):
    s.rect("#aabfc0", 0, 0, 100, 48)
    s.rect(OCEAN, 0, 36, 100, 48)
    for x in range(3, 100, 12):
        s.line(WHITE, (x + 2, 3), (x, 11))
        s.line(WHITE, (x + 4, 15), (x + 1, 23))
    s.poly(SAND, (8, 39), (25, 17), (55, 17), (67, 39))
    s.poly(TEAL, (8, 39), (25, 17), (41, 39))
    s.poly(WHITE, (17, 37), (25, 23), (32, 37))
    s.poly(SAND, (58, 39), (72, 24), (87, 24), (98, 39))
    s.poly(TEAL, (58, 39), (72, 24), (84, 39))
    s.line(WHITE, (0, 42), (16, 42), (21, 40), (35, 40), (39, 42), (60, 42), (68, 44), (84, 44), (90, 42), (100, 42))
    s.line(TEAL, (7, 46), (27, 46), (32, 44), (44, 44))


def breach(s):
    s.rect(NIGHT, 0, 0, 100, 48)
    for x, y in [(5, 9), (16, 18), (10, 30), (72, 10), (82, 27), (92, 19)]:
        sign = 1 if x < 50 else -1
        s.line("#70a897", (x, y), (x + 10 * sign, y), (x + 18 * sign, y + 8))
        s.oval(GOLD, x - 2, y - 2, x + 2, y + 2)
    s.poly(TEAL, (30, 33), (34, 19), (38, 9), (46, 5), (55, 5), (62, 10),
           (67, 20), (72, 34))
    s.poly(INK, (39, 23), (42, 12), (50, 9), (58, 13), (61, 23), (55, 29), (46, 29))
    s.line(WHITE, (44, 19), (48, 19))
    s.line(WHITE, (53, 19), (57, 19))
    s.poly(SKY, (29, 26), (73, 26), (70, 42), (32, 42))
    s.line(WHITE, (24, 44), (77, 44), width=2)
    s.oval(TEAL, 48, 31, 54, 36)


def rail(s):
    s.rect(SKY, 0, 0, 100, 48)
    s.poly(SAND, (0, 32), (16, 28), (36, 24), (58, 29), (78, 27), (100, 31), (100, 48), (0, 48))
    s.line(INK, (7, 44), (98, 44), width=2)
    s.line(TEAL, (2, 47), (97, 47))
    for x in range(11, 96, 11):
        s.line(INK, (x, 44), (x - 4, 48))
    s.rect(TEAL, 8, 19, 70, 36)
    s.poly(RUST, (66, 15), (84, 15), (95, 25), (95, 36), (66, 36))
    s.rect(WHITE, 12, 22, 65, 27)
    for x in range(20, 68, 9):
        s.line(TEAL, (x, 20), (x, 30))
    s.poly(OCEAN, (72, 19), (83, 19), (91, 25), (72, 25))
    s.rect(GOLD, 88, 29, 94, 32)
    for x in (15, 24, 52, 61, 73, 84):
        s.oval(INK, x - 3, 34, x + 3, 40)


def fort(s):
    s.rect("#cabfb1", 0, 0, 100, 48)
    for x in (10, 20, 30, 70, 80, 90):
        s.rect(NIGHT, x - 1, 0, x + 1, 48)
    s.oval(PAPER, 29, 1, 71, 47)
    s.line(INK, (50, 8), (50, 39), width=2)
    s.line(INK, (35, 17), (65, 17), width=2)
    for x in (37, 63):
        s.line(INK, (x - 5, 29), (x, 18), (x + 5, 29))
        s.poly(RUST, (x - 7, 28), (x + 7, 28), (x + 4, 33), (x - 4, 33))
    s.line(TEAL, (42, 40), (58, 40), width=3)


def chelsea(s):
    s.rect(TEAL, 0, 0, 100, 48)
    s.line("#7da295", (1, 38), (99, 38))
    s.line("#7da295", (49, 39), (55, 26), (89, 26), (97, 39))
    s.oval(PAPER, 7, 7, 40, 44)
    s.poly(INK, (18, 19), (28, 17), (33, 24), (28, 32), (18, 29), (15, 24))
    s.line(INK, (20, 19), (16, 10))
    s.line(INK, (31, 21), (37, 17))
    s.line(INK, (28, 31), (32, 40))
    s.line(INK, (18, 28), (9, 33))
    s.rect(INK, 42, 8, 98, 28)
    s.text("CHE 3-0 LIV", (43, 13, 97, 25), WHITE, 7)


def quantum(s):
    s.rect(NIGHT, 0, 0, 100, 48)
    s.line("#59847d", (7, 39), (90, 39))
    s.rect(TEAL, 34, 3, 66, 7)
    for x in (36, 43, 50, 57, 64):
        s.line(GOLD, (x, 7), (x, 24), (50 + (x - 50) * .58, 36), (50 + (x - 50) * .35, 44), width=2)
    for y, half in ((12, 19), (21, 18), (29, 13), (36, 9), (42, 5)):
        s.oval(GOLD, 50 - half, y - 2, 50 + half, y + 2)
        s.line(SAND, (51 - half, y), (49 + half, y))
    s.line(WHITE, (13, 12), (28, 12))
    s.line(WHITE, (73, 21), (86, 21))
    s.line(WHITE, (15, 30), (31, 30))
    s.line(WHITE, (68, 35), (88, 35))


def guiana(s):
    s.rect(OCEAN, 0, 0, 100, 48)
    s.poly(TEAL, (0, 18), (11, 19), (24, 24), (34, 28), (30, 34), (25, 39),
           (23, 45), (18, 48), (9, 48), (7, 42), (11, 35), (5, 28), (0, 27))
    s.poly(TEAL, (64, 4), (72, 0), (100, 0), (100, 41), (86, 44), (80, 37),
           (75, 29), (60, 27), (57, 21), (59, 14), (67, 13))
    s.line(WHITE, (74, 9), (63, 10), (49, 15), (38, 22), (30, 28), width=2)
    s.oval(RUST, 70, 5, 77, 12)
    s.oval(RUST, 26, 24, 33, 31)
    s.poly(WHITE, (36, 21), (32, 27), (41, 26))


def fei(s):
    s.rect("#dcdcc4", 0, 0, 100, 48)
    s.poly(TEAL, (15, 44), (19, 35), (27, 23), (26, 13), (24, 4), (32, 9),
           (39, 5), (40, 13), (49, 21), (51, 30), (44, 34), (35, 29),
           (34, 37), (41, 44))
    s.poly(INK, (15, 44), (19, 30), (25, 18), (25, 11), (28, 14), (29, 25),
           (23, 35), (24, 44))
    s.oval(WHITE, 36, 18, 39, 21)
    s.rect(WHITE, 58, 10, 88, 41)
    s.rect(SAND, 62, 14, 84, 35)
    s.line(TEAL, (65, 24), (71, 30), (82, 17), width=3)


def corgis(s):
    s.rect(SKY, 0, 0, 100, 48)
    s.rect("#aac3ad", 0, 40, 100, 48)
    for x, y in ((5, 12), (45, 7), (61, 15), (94, 8)):
        s.oval(WHITE, x, y, x + 3, y + 3)
    for x, y, jumper in ((5, 7, RUST), (48, 12, TEAL)):
        fur = "#a86e3f"
        s.poly(fur, (x + 10, y + 26), (x, y + 18), (x + 2, y + 26), (x + 10, y + 30))
        s.oval(fur, x + 5, y + 20, x + 31, y + 33)
        s.rect(fur, x + 7, y + 28, x + 12, y + 36)
        s.rect(fur, x + 24, y + 27, x + 29, y + 36)
        s.poly(jumper, (x + 8, y + 21), (x + 25, y + 19), (x + 28, y + 30), (x + 9, y + 31))
        s.line(WHITE, (x + 10, y + 25), (x + 15, y + 27), (x + 20, y + 23), (x + 26, y + 26))
        s.poly(fur, (x + 23, y + 19), (x + 23, y + 5), (x + 30, y + 11),
               (x + 36, y + 6), (x + 38, y + 14), (x + 37, y + 19),
               (x + 43, y + 21), (x + 41, y + 26), (x + 30, y + 26))
        s.poly(WHITE, (x + 32, y + 15), (x + 34, y + 20), (x + 41, y + 21),
               (x + 39, y + 25), (x + 31, y + 26))
        s.oval(INK, x + 33, y + 15, x + 35, y + 17)
        s.oval(INK, x + 40, y + 20, x + 43, y + 22)


def bukhara(s):
    s.rect(SAND, 0, 0, 100, 48)
    s.rect("#729d93", 22, 4, 79, 47)
    s.rect(NIGHT, 26, 7, 75, 47)
    for x in range(30, 75, 8):
        s.poly(GOLD, (x, 8), (x + 2, 11), (x, 14), (x - 2, 11))
    s.poly(OCEAN, (32, 47), (32, 32), (36, 23), (50, 14), (64, 23), (68, 32), (68, 47))
    s.poly(TEAL, (37, 47), (37, 32), (40, 26), (50, 20), (60, 26), (63, 32), (63, 47))
    s.poly(INK, (43, 47), (43, 35), (50, 27), (57, 35), (57, 47))
    s.line(TEAL, (9, 46), (90, 46), width=2)


SCENES = {
    "1": hormuz, "2": riyadh, "3": tunnel, "4": mine, "5": podium, "6": lula, "7": corgis,
    "9": gaza, "11": breach, "12": rail, "13": fort, "24": chelsea, "27": quantum,
    "22": guiana, "28": fei, "42": bukhara,
}


def draw_lead(page, story):
    _, place, region, desk, headline, body, _ = story
    page.draw.rectangle((28, 121, 995, 264), fill="#efe6d4")
    page.draw.rectangle((28, 121, 33, 264), fill=RED)
    page.text((46, 133, 503, 146), f"{place.upper()}   /   {region.upper()}   /   {desk}", "bold", 12, fill=RED)
    page.text((43, 150, 513, 226), headline, "display", 54, minimum=41, lines=2, gap=2)
    page.text((47, 228, 515, 260), body, "sans", 16, minimum=13, lines=2, gap=2)
    s = Scene(page, (531, 121, 996, 265))
    hormuz(s)
    s.rect(NIGHT, 4, 5, 31, 13)
    s.text("PILOT RESCUED", (5, 6, 30, 12), WHITE, 13)
    s.rect(WHITE, 71, 37, 97, 45)
    s.text("DRONE BOAT", (72, 38, 96, 44), INK, 13)
    s.line(INK, (68, 37), (72, 39))
    s.paste()


def draw_secondaries(page, stories):
    for index, (_, place, _, desk, headline, body, _) in enumerate(stories):
        left = 28 + index * 326
        right = left + 316
        page.rule(left, 275, right, RED, 2)
        page.text((left, 281, right, 293), f"{place.upper()}   /   {desk}", "bold", 11, fill=RED)
        page.text((left, 299, right, 319), headline, "display", 20, minimum=14)
        page.text((left, 322, right, 356), body, "sans", 13, minimum=11, lines=3, gap=1)


def draw_scenes(page, scene_rows, stories):
    places = {row[0]: row[1] for row in stories}
    for index, (number, _, caption) in enumerate(scene_rows):
        row, column = divmod(index, 4)
        x = 28 + column * 244
        y = 362 + row * 42
        page.draw.rectangle((x, y, x + 235, y + 37), fill="#eee7d9")
        scene = Scene(page, (x, y, x + 92, y + 38))
        SCENES[number](scene)
        scene.paste()
        page.text((x + 100, y + 7, x + 229, y + 21), caption, "bold", 13, minimum=11)
        page.text((x + 100, y + 23, x + 229, y + 35), places[number], "sans", 11, fill=MUTED)


def draw_stories(page, stories):
    page.text((28, 529, 225, 544), "AROUND THE WORLD", "bold", 16, fill=RED)
    page.text((228, 532, 996, 544), "6 DECEMBER  /  REPORTS AND SCHEDULES", "bold", 11, align="right", fill=MUTED)
    page.draw.line((511, 549, 511, 816), fill=RULE)
    for index, (_, place, _, desk, headline, body, _) in enumerate(stories):
        row, column = divmod(index, 2)
        x = 28 + column * 492
        y = 547 + row * 21
        page.text((x, y, x + 309, y + 11), headline, "bold", 12, minimum=10)
        page.text(
            (x + 309, y + 1, x + 476, y + 11), f"{place} · {desk}", "bold", 9, minimum=8, fill=RED, align="right"
        )
        page.text((x, y + 11, x + 476, y + 21), body, "sans", 10, minimum=9)


def draw_map(page, pins):
    band = (28, 823, 996, 923)

    def project(longitude, latitude):
        return (round(221 + (longitude + 180) * 568 / 360), round(825 + (85 - latitude) * 95 / 165))

    page.draw.rectangle((28, 823, 995, 922), fill="#dee9de")
    for longitude in range(-180, 181, 30):
        x, _ = project(longitude, 0)
        page.draw.line((x, 825, x, 920), fill="#cbded3")
    for latitude in range(-60, 61, 30):
        _, y = project(0, latitude)
        page.rule(221, y, 789, "#cbded3")
    for outline in CONTINENTS:
        page.draw.polygon([project(*coordinate) for coordinate in outline], fill="#a9c1b0")
    page.text((38, 838, 238, 858), "WORLD MAP", "display", 24)
    page.text((53, 865, 218, 877), "Story location", "bold", 11, fill=RED)
    page.text((53, 886, 218, 898), "Geographic reference", "bold", 11, fill=MUTED)
    page.draw.ellipse((39, 865, 46, 872), fill=RED)
    page.draw.ellipse((39, 886, 46, 893), outline=MUTED, width=1)

    plotted = []
    for name, lon, lat, kind in pins:
        longitude, latitude = float(lon), float(lat)
        assert -180 <= longitude <= 180 and -90 <= latitude <= 90
        assert kind in {"Story", "Reference"}
        x, y = project(longitude, latitude)
        lx, ly = MAP_LABELS[name]
        label_width = font("bold", 11).getbbox(name)[2]
        color = RED if kind == "Story" else MUTED
        label = (lx, ly, lx + label_width + 2, ly + 12)
        dot = (x - 1, y - 1, x + 2, y + 2)
        backing = (lx - 1, ly - 1, label[2] + 1, label[3])
        assert inside(band, backing) and inside(band, dot)
        end_x = min(max(x, lx - 2), label[2] + 1)
        end_y = min(max(y, ly - 2), ly + 10)
        path = [(x, y)]
        if name == "Hanoi":
            path.append((728, 875))
        path.append((end_x, end_y))
        page.draw.line(path, fill=color)
        plotted.append((color, kind, label, backing, dot, name))
    for index, (color, kind, label, backing, dot, name) in enumerate(plotted):
        assert not any(intersects(other_dot, backing) for _, _, _, _, other_dot, _ in plotted), name
        for _, _, _, other_backing, other_dot, other_name in plotted[:index]:
            assert not intersects(dot, other_dot), (name, other_name)
            assert not intersects(backing, other_backing), (name, other_name)
        page.draw.rectangle((backing[0], backing[1], backing[2] - 1, backing[3] - 1), fill="#dee9de")
        page.draw.ellipse((dot[0], dot[1], dot[2] - 1, dot[3] - 1),
                          fill=color if kind == "Story" else WHITE, outline=color)
        page.text(label, name, "bold", 11, fill=color)


def draw_timeline(page, timeline):
    page.text((28, 929, 210, 944), "UTC TIMELINE", "bold", 15, fill=RED)
    page.text((212, 932, 996, 944), "times approximate, UTC  /  event, report and scheduled times", "sans", 11, fill=MUTED)
    for index, (day, time, event, _) in enumerate(timeline):
        x = 28 + index * 121
        page.rule(x, 946, x + 115, RED, 2)
        page.text((x, 950, x + 118, 961), f"{day}  {time}", "mono", 10, fill=RED)
        page.text((x, 963, x + 119, 975), event, "bold", 10, minimum=8)


def compose():
    markdown = (ROOT / "CONTENT.md").read_text(encoding="utf-8")
    stories = table(markdown, "Stories", 7)
    scene_rows = table(markdown, "Illustrated scenes", 3)
    pins = table(markdown, "Map pins", 4)
    timeline = table(markdown, "UTC timeline", 4)
    date_check = markdown.split("\n## Date check\n\n", 1)[1].split("\n\n", 1)[0]
    footer = markdown.split("\n## Sources footer\n\n", 1)[1].split("\n\n", 1)[0]
    masthead = markdown.splitlines()[0].removeprefix("# ")
    dateline = markdown.splitlines()[1]
    story_count = len(stories)
    region_count = len({row[2] for row in stories})

    assert story_count == len({row[0] for row in stories}) == len({row[4] for row in stories}) == 30
    assert region_count == 9 and len(stories[4:]) == 26
    assert [row[0] for row in stories[:4]] == ["1", "2", "3", "4"]
    assert len(scene_rows) == len({row[2] for row in scene_rows}) == 16
    assert {row[0] for row in scene_rows} == SCENES.keys() <= {row[0] for row in stories}
    assert len(pins) == 15 and {row[0] for row in pins} == MAP_LABELS.keys()
    assert len(timeline) == len({row[2] for row in timeline}) == 8
    times = [datetime.strptime(f"2026 {day} {time.lstrip('~')}", "%Y %d %b %H:%M") for day, time, _, _ in timeline]
    assert times == sorted(set(times))

    assert dateline == f"{EDITION:%A} {EDITION.day} {EDITION:%B %Y}"
    ordinal = (EDITION - date(EDITION.year, 1, 1)).days + 1
    year_length = (date(EDITION.year + 1, 1, 1) - date(EDITION.year, 1, 1)).days
    assert (EDITION.weekday(), ordinal, year_length) == (6, 340, 365)
    assert date_check == (
        "DATE CHECK — 6 December 2026 was a Sunday. 2026 is not a leap year; "
        "6 December is day 340 of 365. This edition covers Sunday-dated reporting and scheduled Sunday events."
    )

    page = Page()
    page.rule(28, 17, 996, INK, 3)
    page.rule(28, 17, 236, RED, 3)
    page.text((28, 26, 996, 82), masthead, "display", 76, minimum=63)
    page.text((28, 87, 573, 112), dateline, "display", 25)
    page.text((578, 92, 996, 109),
              f"{story_count} stories  ·  {region_count} regions  ·  {len(scene_rows)} scenes",
              "bold", 17, fill=RED, align="right")
    page.rule(28, 114, 996, INK)
    draw_lead(page, stories[0])
    draw_secondaries(page, stories[1:4])
    draw_scenes(page, scene_rows, stories)
    draw_stories(page, stories[4:])
    draw_map(page, pins)
    draw_timeline(page, timeline)
    page.draw.rectangle((28, 978, 995, 998), fill=INK)
    page.text((35, 983, 989, 995), date_check, "bold", 11, fill=WHITE, align="center")
    page.text((28, 1003, 996, 1015), footer, "sans", 10, fill=MUTED, align="center")

    expected = [masthead, dateline, date_check, footer, "CHE 3-0 LIV"]
    expected.extend(row[4] for row in stories)
    expected.extend(row[5] for row in stories)
    expected.extend(row[2] for row in scene_rows)
    expected.extend(row[0] for row in pins)
    expected.extend(row[2] for row in timeline)
    page.audit(expected)
    return page


def main():
    page = compose()
    image = page.image.quantize(colors=96, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
    output = ROOT / "entry.png"
    image.save(output, optimize=True)
    data = output.read_bytes()
    assert image.size == (1024, 1024) and len(data) < 150_000
    print(f"OK entry.png {len(data)} bytes SHA-256 {sha256(data).hexdigest()} {len(page.boxes)} text boxes audited")


if __name__ == "__main__":
    main()
