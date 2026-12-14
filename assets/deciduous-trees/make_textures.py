"""Author small birch atlases using the already installed Pillow."""
import math
import random
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

FOLDER = Path(__file__).parent
LEAF = FOLDER / "birch_leaves.png"
BARK = FOLDER / "birch_bark.png"
assert not LEAF.exists() and not BARK.exists(), "Refusing to overwrite textures"
rng = random.Random(8127)

atlas = Image.new("RGBA", (2048, 2048), (79, 100, 57, 0))
draw = ImageDraw.Draw(atlas)


def leaf(base, angle, length, width):
    ux, uy = math.cos(angle), math.sin(angle)
    vx, vy = -uy, ux
    polygon = []
    for side in (1, -1):
        steps = range(19) if side == 1 else range(18, -1, -1)
        for index in steps:
            t = index / 18
            spread = math.sin(math.pi * t) ** 0.85 * (1.12 - 0.53 * t)
            spread *= 1.0 if index % 2 else 0.88
            polygon.append((base[0] + ux * length * t + vx * width * spread * side / 2,
                            base[1] + uy * length * t + vy * width * spread * side / 2))
    shade = rng.randint(-12, 14)
    color = (90 + shade, 111 + shade, 62 + shade // 2, 255)
    draw.polygon(polygon, fill=color)
    tip = (base[0] + ux * length * 0.91, base[1] + uy * length * 0.91)
    vein = (119 + shade, 132 + shade, 78 + shade // 2, 255)
    draw.line([base, tip], fill=vein, width=2)
    for t in (0.25, 0.43, 0.61, 0.76):
        center = (base[0] + ux * length * t, base[1] + uy * length * t)
        for side in (-1, 1):
            end = (center[0] + ux * length * 0.12 + vx * width * 0.31 * side,
                   center[1] + uy * length * 0.12 + vy * width * 0.31 * side)
            draw.line([center, end], fill=vein, width=1)


for tile in range(4):
    ox, oy = (tile % 2) * 1024, (tile // 2) * 1024
    stem = [(ox + 510 + 32 * math.sin(i * 0.6 + tile), oy + 958 - i * 73) for i in range(12)]
    draw.line(stem, fill=(94, 85, 61, 255), width=7)
    for index in range(1, 11):
        center = stem[index]
        for side in (-1, 1):
            reach = rng.uniform(150, 250) * (1 - 0.035 * index)
            end = (center[0] + side * reach, center[1] - rng.uniform(40, 90))
            draw.line([center, end], fill=(100, 93, 64, 255), width=4)
            for fraction, offset in ((0.42, 0.55), (0.8, -0.15), (1.0, 0.4)):
                base = (center[0] + (end[0] - center[0]) * fraction,
                        center[1] + (end[1] - center[1]) * fraction)
                angle = -math.pi / 2 + side * (0.9 + offset + rng.uniform(-0.18, 0.18))
                leaf(base, angle, rng.uniform(105, 146), rng.uniform(88, 124))
    leaf(stem[-1], -math.pi / 2, 105, 100)
atlas = atlas.resize((1024, 1024), Image.Resampling.LANCZOS)
atlas.save(LEAF)

size = (512, 1024)
bark = Image.new("RGB", size)
pixels = bark.load()
for y in range(size[1]):
    for x in range(size[0]):
        shade = int(7 * math.sin(x / 31) + 3 * math.sin(y / 67) + rng.uniform(-4, 4))
        pixels[x, y] = (205 + shade, 204 + shade, 190 + shade)
draw = ImageDraw.Draw(bark)
for _ in range(800):
    x, y = rng.randrange(512), rng.randrange(1024)
    length = rng.randint(3, 44)
    shade = rng.randint(121, 178)
    draw.line([(x, y), (x + length, y + rng.choice((-1, 0, 1)))],
              fill=(shade, shade, shade - 7), width=rng.choice((1, 1, 2)))
for _ in range(110):
    x, y = rng.randrange(512), rng.randrange(1024)
    length, thick = rng.randint(5, 54), rng.randint(1, 6)
    shade = rng.randint(38, 79)
    points = [(x, y), (x + length * 0.6, y - 1), (x + length, y + thick * 0.2),
              (x + length * 0.8, y + thick), (x + 2, y + thick * 0.7)]
    draw.polygon(points, fill=(shade + 3, shade + 2, shade))
for _ in range(75):
    x, y = rng.randrange(512), rng.randrange(910, 1024)
    draw.line([(x, y), (x + rng.randint(-9, 9), y + rng.randint(12, 70))],
              fill=(rng.randint(63, 105),) * 3, width=rng.randint(1, 5))
bark.filter(ImageFilter.GaussianBlur(0.25)).save(BARK)

assert Image.open(LEAF).size == (1024, 1024)
assert atlas.getchannel("A").getextrema() == (0, 255)
assert Image.open(BARK).size == (512, 1024)
print("TEXTURES_PASS", LEAF.name, BARK.name)
