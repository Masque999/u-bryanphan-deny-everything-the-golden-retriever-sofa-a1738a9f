#!/usr/bin/env python3
"""Editorial cartoon: a golden retriever denies the exploded sofa cushion.

Pure-stdlib raster drawing. Writes one 1024x1024 PNG to
$MAKEFUN_OUTPUT_DIR/entry.png (default /output). Deterministic.
"""
import math
import os
import struct
import zlib

W = H = 1024
px = bytearray(W * H * 3)

INK = (43, 30, 24)
WALL = (31, 111, 120)
WALL_D = (24, 92, 102)
FLOOR = (138, 75, 50)
FLOOR_D = (110, 56, 38)
SOFA = (156, 52, 58)
SOFA_D = (122, 38, 46)
SOFA_L = (190, 78, 80)
GOLD = (232, 169, 78)
GOLD_D = (201, 126, 46)
GOLD_L = (247, 203, 125)
CREAM = (255, 240, 214)
FLUFF = (252, 250, 244)
FLUFF_S = (216, 222, 226)
WHITE = (255, 255, 255)


def put(x, y, c):
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        px[i:i + 3] = bytes(c)


def rect(x0, y0, x1, y1, c):
    x0, x1 = max(0, int(x0)), min(W - 1, int(x1))
    y0, y1 = max(0, int(y0)), min(H - 1, int(y1))
    row = bytes(c) * (x1 - x0 + 1)
    for y in range(y0, y1 + 1):
        i = (y * W + x0) * 3
        px[i:i + len(row)] = row


def ellipse(cx, cy, rx, ry, c):
    for y in range(int(cy - ry), int(cy + ry) + 1):
        t = (y - cy) / ry
        if abs(t) > 1:
            continue
        dx = rx * math.sqrt(1 - t * t)
        rect(cx - dx, y, cx + dx, y, c)


def circle(cx, cy, r, c):
    ellipse(cx, cy, r, r, c)


def polygon(points, c):
    ys = [p[1] for p in points]
    for y in range(int(min(ys)), int(max(ys)) + 1):
        nodes = []
        n = len(points)
        for i in range(n):
            x1, y1 = points[i]
            x2, y2 = points[(i + 1) % n]
            if (y1 <= y < y2) or (y2 <= y < y1):
                nodes.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
        nodes.sort()
        for i in range(0, len(nodes) - 1, 2):
            rect(nodes[i], y, nodes[i + 1], y, c)


def line(x1, y1, x2, y2, width, c):
    steps = max(2, int(math.hypot(x2 - x1, y2 - y1) * 1.5))
    for i in range(steps + 1):
        t = i / steps
        circle(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t, width / 2, c)


def polyline(points, width, c, close=False):
    pts = list(points) + ([points[0]] if close else [])
    for a, b in zip(pts, pts[1:]):
        line(a[0], a[1], b[0], b[1], width, c)


def ellipse_outline(cx, cy, rx, ry, width, c, a0=0.0, a1=2 * math.pi):
    steps = max(24, int((a1 - a0) * max(rx, ry) / 3))
    prev = None
    for i in range(steps + 1):
        a = a0 + (a1 - a0) * i / steps
        p = (cx + rx * math.cos(a), cy + ry * math.sin(a))
        if prev:
            line(prev[0], prev[1], p[0], p[1], width, c)
        prev = p


def rounded_rect(x0, y0, x1, y1, r, c):
    rect(x0 + r, y0, x1 - r, y1, c)
    rect(x0, y0 + r, x1, y1 - r, c)
    for cx, cy in ((x0 + r, y0 + r), (x1 - r, y0 + r),
                   (x0 + r, y1 - r), (x1 - r, y1 - r)):
        circle(cx, cy, r, c)


def puff(cx, cy, r):
    """One cloud of cushion stuffing with a soft shadow edge."""
    for dx, dy, rr in ((-0.55, 0.15, 0.62), (0.0, -0.25, 0.78),
                       (0.55, 0.12, 0.64), (0.0, 0.28, 0.7)):
        circle(cx + dx * r, cy + dy * r + 5, rr * r, FLUFF_S)
    for dx, dy, rr in ((-0.55, 0.15, 0.62), (0.0, -0.25, 0.78),
                       (0.55, 0.12, 0.64), (0.0, 0.28, 0.7)):
        circle(cx + dx * r, cy + dy * r, rr * r, FLUFF)


FONT = {
    "A": [".###.", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"],
    "C": [".####", "#....", "#....", "#....", "#....", "#....", ".####"],
    "D": ["####.", "#...#", "#...#", "#...#", "#...#", "#...#", "####."],
    "E": ["#####", "#....", "#....", "####.", "#....", "#....", "#####"],
    "H": ["#...#", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"],
    "I": ["#####", "..#..", "..#..", "..#..", "..#..", "..#..", "#####"],
    "M": ["#...#", "##.##", "#.#.#", "#...#", "#...#", "#...#", "#...#"],
    "N": ["#...#", "##..#", "#.#.#", "#..##", "#...#", "#...#", "#...#"],
    "O": [".###.", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."],
    "P": ["####.", "#...#", "#...#", "####.", "#....", "#....", "#...."],
    "T": ["#####", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."],
    "V": ["#...#", "#...#", "#...#", "#...#", "#...#", ".#.#.", "..#.."],
    "W": ["#...#", "#...#", "#...#", "#.#.#", "#.#.#", "##.##", "#...#"],
    ".": [".....", ".....", ".....", ".....", ".....", ".##..", ".##.."],
    " ": ["....."] * 7,
}


def text(cx, y, s, scale, c):
    width = len(s) * 6 * scale - scale
    x = cx - width // 2
    for ch in s:
        glyph = FONT[ch]
        for gy, row in enumerate(glyph):
            for gx, bit in enumerate(row):
                if bit == "#":
                    rect(x + gx * scale, y + gy * scale,
                         x + gx * scale + scale - 1,
                         y + gy * scale + scale - 1, c)
        x += 6 * scale


def draw():
    # Room: teal wall, skirting, plank floor.
    rect(0, 0, W - 1, 812, WALL)
    for x in range(0, W, 128):
        rect(x, 0, x + 3, 812, WALL_D)
    rect(0, 796, W - 1, 820, CREAM)
    rect(0, 820, W - 1, H - 1, FLOOR)
    for y in (868, 920, 972):
        rect(0, y, W - 1, y + 5, FLOOR_D)
    for x in (140, 420, 700, 900):
        rect(x, 820, x + 5, H - 1, FLOOR_D)

    # Crooked picture frame, knocked askew by the blast.
    frame = [(58, 250), (196, 226), (214, 356), (76, 382)]
    polygon(frame, GOLD_D)
    inner = [(76, 262), (188, 242), (202, 344), (90, 364)]
    polygon(inner, CREAM)
    circle(140, 292, 24, GOLD)
    ellipse(140, 330, 34, 22, GOLD)
    line(112, 272, 96, 318, 13, GOLD_D)
    line(168, 272, 184, 318, 13, GOLD_D)

    # Sofa back and arms.
    rounded_rect(96, 392, 928, 756, 70, SOFA_D)
    rounded_rect(112, 408, 912, 742, 62, SOFA)
    for x in (300, 512, 724):
        line(x, 430, x, 640, 7, SOFA_D)
    # Intact side seat cushions.
    rounded_rect(150, 636, 356, 756, 34, SOFA_L)
    rounded_rect(668, 636, 874, 756, 34, SOFA_L)
    ellipse_outline(253, 696, 96, 54, 6, SOFA_D)
    ellipse_outline(771, 696, 96, 54, 6, SOFA_D)
    # The middle cushion: two torn halves, jagged seams facing in.
    left_torn = [(338, 632), (452, 620), (428, 664), (462, 690),
                 (424, 716), (456, 748), (338, 760)]
    right_torn = [(686, 632), (572, 620), (596, 664), (562, 690),
                  (600, 716), (568, 748), (686, 760)]
    polygon(left_torn, SOFA_L)
    polygon(right_torn, SOFA_L)
    polyline(left_torn[1:], 7, INK)
    polyline(right_torn[1:], 7, INK)
    # Arms over everything at the sides.
    rounded_rect(64, 540, 196, 800, 56, SOFA)
    rounded_rect(828, 540, 960, 800, 56, SOFA)
    ellipse(130, 560, 66, 42, SOFA_L)
    ellipse(894, 560, 66, 42, SOFA_L)
    ellipse_outline(130, 560, 66, 42, 7, INK)
    ellipse_outline(894, 560, 66, 42, 7, INK)
    rect(120, 800, 156, 852, INK)
    rect(868, 800, 904, 852, INK)

    # Explosion of stuffing behind and around the dog.
    for cx, cy, r in ((300, 560, 74), (724, 560, 74), (238, 652, 66),
                      (786, 652, 66), (360, 470, 58), (664, 470, 58),
                      (512, 448, 66)):
        puff(cx, cy, r)
    # Exposed springs poking out of the wreck.
    for sx, sy in ((392, 700), (632, 700)):
        pts = [(sx + (18 if i % 2 else -18), sy - i * 13) for i in range(6)]
        polyline(pts, 7, (90, 96, 104))

    # Tail, sweeping proudly out to the right with fluff stuck to it.
    polyline([(640, 740), (760, 772), (848, 726)], 52, GOLD_D)
    polyline([(640, 736), (756, 764), (840, 722)], 34, GOLD)
    puff(852, 716, 34)

    # Dog body, sitting squarely in the crater.
    ellipse(512, 668, 178, 196, INK)
    ellipse(512, 662, 168, 188, GOLD)
    ellipse(512, 700, 104, 142, CREAM)
    # Hind legs and paws planted wide.
    ellipse(356, 796, 92, 52, GOLD)
    ellipse(668, 796, 92, 52, GOLD)
    ellipse_outline(356, 796, 92, 52, 7, INK, 0.15 * math.pi, 0.95 * math.pi)
    ellipse_outline(668, 796, 92, 52, 7, INK, 0.05 * math.pi, 0.85 * math.pi)
    for tx in (312, 356, 400, 624, 668, 712):
        line(tx, 822, tx, 842, 6, INK)
    # Front legs, straight and formal, paws together on the fluff.
    rounded_rect(442, 676, 500, 836, 26, GOLD)
    rounded_rect(524, 676, 582, 836, 26, GOLD)
    line(442, 700, 442, 820, 7, GOLD_D)
    line(582, 700, 582, 820, 7, GOLD_D)
    ellipse(470, 842, 44, 24, GOLD_L)
    ellipse(554, 842, 44, 24, GOLD_L)
    for tx in (452, 474, 536, 558):
        line(tx, 842, tx, 860, 6, INK)

    # Ears, then the head held high.
    ellipse(382, 452, 56, 128, GOLD_D)
    ellipse(642, 452, 56, 128, GOLD_D)
    ellipse_outline(382, 452, 56, 128, 7, INK)
    ellipse_outline(642, 452, 56, 128, 7, INK)
    circle(512, 408, 152, INK)
    circle(512, 402, 144, GOLD)
    ellipse(512, 330, 118, 74, GOLD_L)
    # Muzzle lifted, nose in the air.
    ellipse(512, 462, 86, 62, CREAM)
    ellipse(512, 424, 40, 27, INK)
    ellipse(498, 415, 13, 8, (120, 104, 96))
    line(512, 450, 512, 478, 7, INK)
    # Smug little smirk, off to one side.
    ellipse_outline(512, 470, 52, 30, 8, INK, 0.12 * math.pi, 0.62 * math.pi)
    # Eyes serenely shut; brows raised in innocence.
    ellipse_outline(442, 386, 34, 20, 10, INK, 1.08 * math.pi, 1.92 * math.pi)
    ellipse_outline(582, 386, 34, 20, 10, INK, 1.08 * math.pi, 1.92 * math.pi)
    ellipse_outline(442, 348, 38, 18, 8, GOLD_D, 1.15 * math.pi, 1.85 * math.pi)
    ellipse_outline(582, 348, 38, 18, 8, GOLD_D, 1.15 * math.pi, 1.85 * math.pi)
    # Rosy cheeks and a tell-tale puff balanced on the head.
    ellipse(408, 452, 26, 15, (240, 150, 120))
    ellipse(616, 452, 26, 15, (240, 150, 120))
    puff(512, 252, 42)
    puff(430, 282, 26)

    # Foreground drift of fluff burying the seat and spilling to the floor.
    for cx, cy, r in ((250, 796, 62), (386, 828, 70), (512, 856, 76),
                      (640, 828, 70), (776, 796, 62), (170, 880, 52),
                      (330, 916, 60), (512, 936, 66), (694, 916, 60),
                      (854, 880, 52), (512, 788, 54)):
        puff(cx, cy, r)
    # Flying bits, frozen mid-air all over the room.
    bits = [(150, 470, 26), (880, 440, 30), (232, 330, 22), (806, 300, 24),
            (120, 640, 24), (908, 640, 26), (330, 250, 20), (700, 238, 22),
            (196, 760, 28), (836, 768, 28), (452, 196, 18), (596, 188, 20)]
    for cx, cy, r in bits:
        puff(cx, cy, r)

    # Torn cushion-fabric scraps and a sprung coil, stranded on the fluff.
    scrap_l = [(196, 724), (292, 696), (268, 742), (308, 752), (236, 786),
               (188, 762)]
    scrap_r = [(828, 724), (732, 696), (756, 742), (716, 752), (788, 786),
               (836, 762)]
    polygon(scrap_l, SOFA_L)
    polygon(scrap_r, SOFA_L)
    polyline(scrap_l, 6, INK, close=True)
    polyline(scrap_r, 6, INK, close=True)
    coil = [(742 + (20 if i % 2 else -20), 856 - i * 14) for i in range(6)]
    polyline(coil, 7, (90, 96, 104))
    puff(742, 772, 24)

    # The denial itself, in a speech bubble.
    polygon([(468, 176), (556, 176), (520, 252)], WHITE)
    polyline([(468, 176), (520, 252), (556, 176)], 7, INK)
    rounded_rect(168, 40, 856, 188, 44, INK)
    rounded_rect(176, 48, 848, 180, 38, WHITE)
    text(512, 68, "I HAVE NO IDEA", 6, INK)
    text(512, 122, "WHAT HAPPENED.", 6, INK)


def png_bytes():
    raw = bytearray()
    stride = W * 3
    for y in range(H):
        raw.append(0)
        raw += px[y * stride:(y + 1) * stride]

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data
                + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    ihdr = struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
            + chunk(b"IEND", b""))


def main():
    draw()
    data = png_bytes()
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "entry.png")
    with open(path, "wb") as f:
        f.write(data)
    with open(path, "rb") as f:
        back = f.read()
    assert back == data and back[:8] == b"\x89PNG\r\n\x1a\n"
    assert len(back) <= 1048576
    print("wrote", path, len(back), "bytes")


if __name__ == "__main__":
    main()
