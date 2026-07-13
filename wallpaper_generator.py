"""
MoodWall - wallpaper_generator.py
----------------------------------
Generates a 1920x1080 abstract wallpaper image for a given mood using
Pillow. Each call introduces slight randomization so consecutive images
for the same mood never look identical.

Images are written to %TEMP%\\moodwall\\ (resolved via tempfile so it
works on any Windows account) and the file path is returned so
wallpaper_setter.py can hand it to the Windows API.
"""

import os
import math
import random
import tempfile
import time

from PIL import Image, ImageDraw, ImageFilter

import config
import mood_classifier as mc


def _wallpaper_dir():
    d = os.path.join(tempfile.gettempdir(), config.WALLPAPER_SUBFOLDER)
    os.makedirs(d, exist_ok=True)
    return d


def _lerp(a, b, t):
    return a + (b - a) * t


def _lerp_color(c1, c2, t):
    return tuple(int(_lerp(c1[i], c2[i], t)) for i in range(3))


# ---------------------------------------------------------------------
# Mood-specific renderers
# ---------------------------------------------------------------------
def _render_calm(img, draw, w, h, rng):
    """Soft, slow vertical gradient in cool blues/greens with a few large,
    gently blurred blobs drifting across it."""
    top = rng.choice([(20, 40, 70), (15, 55, 65), (25, 45, 60)])
    bottom = rng.choice([(60, 110, 130), (40, 100, 110), (55, 120, 130)])

    for y in range(h):
        t = y / h
        color = _lerp_color(top, bottom, t)
        draw.line([(0, y), (w, y)], fill=color)

    blob_layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    blob_draw = ImageDraw.Draw(blob_layer)
    for _ in range(rng.randint(4, 7)):
        cx = rng.randint(0, w)
        cy = rng.randint(0, h)
        r = rng.randint(150, 420)
        color = rng.choice([(120, 200, 190), (100, 170, 210), (150, 210, 170)])
        alpha = rng.randint(35, 70)
        blob_draw.ellipse(
            [cx - r, cy - r, cx + r, cy + r],
            fill=(color[0], color[1], color[2], alpha),
        )
    blob_layer = blob_layer.filter(ImageFilter.GaussianBlur(radius=rng.randint(60, 120)))
    img.paste(Image.alpha_composite(img.convert("RGBA"), blob_layer).convert("RGB"), (0, 0))


def _render_focused(img, draw, w, h, rng):
    """Minimal, muted, low-contrast geometric shapes on a flat backdrop --
    evokes a clean, distraction-free workspace."""
    base = rng.choice([(235, 233, 228), (230, 232, 230), (225, 228, 232)])
    draw.rectangle([0, 0, w, h], fill=base)

    accent = rng.choice([(190, 195, 200), (200, 190, 185), (185, 195, 190)])
    line_accent = rng.choice([(170, 175, 180), (180, 172, 168)])

    # A restrained grid of thin lines.
    spacing = rng.choice([160, 192, 224])
    offset = rng.randint(-40, 40)
    for x in range(offset, w, spacing):
        draw.line([(x, 0), (x, h)], fill=line_accent, width=1)
    for y in range(offset, h, spacing):
        draw.line([(0, y), (w, y)], fill=line_accent, width=1)

    # A handful of quiet rectangles/circles, low contrast, non-overlapping-ish.
    for _ in range(rng.randint(3, 6)):
        shape_w = rng.randint(120, 380)
        shape_h = rng.randint(120, 380)
        x0 = rng.randint(0, max(1, w - shape_w))
        y0 = rng.randint(0, max(1, h - shape_h))
        if rng.random() < 0.5:
            draw.rectangle([x0, y0, x0 + shape_w, y0 + shape_h], fill=accent)
        else:
            draw.ellipse([x0, y0, x0 + shape_w, y0 + shape_h], fill=accent)


def _render_frustrated(img, draw, w, h, rng):
    """Sharp jagged shapes, warm/red tones, high contrast -- visually
    conveys tension without being unpleasant to look at from across a room."""
    bg = rng.choice([(30, 10, 10), (35, 12, 8), (25, 8, 12)])
    draw.rectangle([0, 0, w, h], fill=bg)

    hot_colors = [(210, 40, 30), (230, 90, 20), (200, 20, 40), (240, 130, 30)]

    # Jagged polygon "shards" radiating from random points.
    for _ in range(rng.randint(8, 14)):
        cx = rng.randint(0, w)
        cy = rng.randint(0, h)
        spikes = rng.randint(5, 9)
        base_r = rng.randint(60, 220)
        points = []
        for i in range(spikes * 2):
            angle = (math.pi * 2 / (spikes * 2)) * i
            r = base_r if i % 2 == 0 else base_r * rng.uniform(0.25, 0.5)
            points.append((cx + r * math.cos(angle), cy + r * math.sin(angle)))
        color = rng.choice(hot_colors)
        draw.polygon(points, fill=color)

    # A few stark diagonal streaks for extra tension.
    for _ in range(rng.randint(3, 6)):
        x1 = rng.randint(0, w)
        y1 = rng.randint(0, h)
        length = rng.randint(300, 900)
        angle = rng.uniform(0, math.pi * 2)
        x2 = int(x1 + length * math.cos(angle))
        y2 = int(y1 + length * math.sin(angle))
        draw.line([(x1, y1), (x2, y2)], fill=rng.choice(hot_colors), width=rng.randint(2, 6))


def _render_neutral(img, draw, w, h, rng):
    """Gentle default pattern -- soft diagonal bands in muted neutral tones,
    used when nothing distinctive is being detected."""
    c1 = rng.choice([(200, 198, 195), (195, 197, 200), (198, 195, 198)])
    c2 = rng.choice([(160, 158, 155), (150, 155, 160), (162, 158, 160)])

    band_width = rng.randint(80, 140)
    for i in range(-h, w + h, band_width):
        t = (i % (band_width * 4)) / (band_width * 4)
        color = _lerp_color(c1, c2, t)
        draw.polygon(
            [(i, 0), (i + band_width, 0), (i + band_width - h, h), (i - h, h)],
            fill=color,
        )


_RENDERERS = {
    mc.CALM: _render_calm,
    mc.FOCUSED: _render_focused,
    mc.FRUSTRATED: _render_frustrated,
    mc.NEUTRAL: _render_neutral,
}


def generate_wallpaper(mood, seed=None):
    """
    Render a wallpaper for the given mood and save it to
    %TEMP%\\moodwall\\<mood>_<timestamp>.png

    Returns the absolute file path (Windows requires an absolute path
    for SystemParametersInfoW).
    """
    rng = random.Random(seed)  # seed=None -> fresh randomness each call

    w, h = config.WALLPAPER_WIDTH, config.WALLPAPER_HEIGHT
    img = Image.new("RGB", (w, h), (0, 0, 0))
    draw = ImageDraw.Draw(img)

    renderer = _RENDERERS.get(mood, _render_neutral)
    renderer(img, draw, w, h, rng)

    out_dir = _wallpaper_dir()
    filename = f"{mood.lower()}_{int(time.time())}.png"
    out_path = os.path.abspath(os.path.join(out_dir, filename))
    img.save(out_path, "PNG")
    return out_path
