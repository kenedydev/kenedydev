import base64
import io
import math
from pathlib import Path

import numpy as np
from fontTools.pens.basePen import BasePen
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont
from PIL import Image, ImageDraw, ImageFilter, ImageFont

from geometry import num, path_length

FONT_DIR = Path(__file__).resolve().parent.parent / "fonts"
FONT_FILES = {
    "mono": FONT_DIR / "JetBrainsMono-Medium.ttf",
    "saira": FONT_DIR / "SairaExpanded-Bold.ttf",
    "audiowide": FONT_DIR / "Audiowide-Regular.ttf",
    "bruno": FONT_DIR / "BrunoAce-Regular.ttf",
}
FONTS = {name: TTFont(file) for name, file in FONT_FILES.items()}


def text_width(text, size, font="mono"):
    tt = FONTS[font]
    cmap, metrics = tt.getBestCmap(), tt["hmtx"]
    return sum(metrics[cmap[ord(c)]][0] for c in text) * size / tt["head"].unitsPerEm


def text_path(text, x, y, size, font="mono"):
    tt = FONTS[font]
    glyphs, cmap, metrics = tt.getGlyphSet(), tt.getBestCmap(), tt["hmtx"]
    scale = size / tt["head"].unitsPerEm
    pen = SVGPathPen(glyphs, ntos=num)
    for c in text:
        glyph = cmap[ord(c)]
        glyphs[glyph].draw(TransformPen(pen, (scale, 0, 0, -scale, x, y)))
        x += metrics[glyph][0] * scale
    return pen.getCommands()


def wrap(text, width, size):
    lines = [""]
    for word in text.split():
        trial = f"{lines[-1]} {word}".strip()
        if lines[-1] and text_width(trial, size) > width:
            lines.append(word)
        else:
            lines[-1] = trial
    return lines


def wrap_evenly(text, width, size):
    lines = narrower = wrap(text, width, size)
    while len(narrower) == len(lines) and text_width(narrower[-1], size) < width * .4:
        lines, width = narrower, width - size * .6
        narrower = wrap(text, width, size)
    return lines if len(narrower) > len(lines) else narrower


class FlattenPen(BasePen):
    def __init__(self, glyphs, scale, x, y, steps):
        super().__init__(glyphs)
        self.scale, self.x, self.y, self.steps = scale, x, y, steps
        self.rings = []

    def add_point(self, p):
        point = (self.x + p[0] * self.scale, self.y - p[1] * self.scale)
        if not self.rings[-1] or point != self.rings[-1][-1]:
            self.rings[-1].append(point)

    def _moveTo(self, p):
        self.rings.append([])
        self.add_point(p)

    def _lineTo(self, p):
        self.add_point(p)

    def _curveToOne(self, a, b, c):
        start = self._getCurrentPoint()
        for i in range(1, self.steps + 1):
            t = i / self.steps
            u = 1 - t
            self.add_point(tuple(u ** 3 * start[j] + 3 * u * u * t * a[j] + 3 * u * t * t * b[j] + t ** 3 * c[j] for j in (0, 1)))

    def _closePath(self):
        ring = self.rings[-1]
        if len(ring) > 1 and ring[0] == ring[-1]:
            ring.pop()


def glyph_rings(char, x, y, size, font, steps=8):
    tt = FONTS[font]
    glyphs = tt.getGlyphSet()
    pen = FlattenPen(glyphs, size / tt["head"].unitsPerEm, x, y, steps)
    glyphs[tt.getBestCmap()[ord(char)]].draw(pen)
    return sorted((ring for ring in pen.rings if len(ring) > 2), key=path_length, reverse=True)


def alpha(image, blur=0):
    if blur:
        image = image.filter(ImageFilter.GaussianBlur(float(blur)))
    return np.asarray(image, float) / 255


def webp_image(opacity, color, box, quality):
    x, y, width, height = box
    mask = Image.fromarray((np.clip(opacity, 0, 1) * 255).round().astype("uint8"))
    (columns, rows), (left, top, right, bottom) = mask.size, mask.getbbox()
    box = (x + left * width / columns, y + top * height / rows, (right - left) * width / columns, (bottom - top) * height / rows)
    mask = mask.crop((left, top, right, bottom))
    red, green, blue = (int(color[i:i + 2], 16) for i in (1, 3, 5))
    image = Image.new("RGBA", mask.size, (red, green, blue, 0))
    image.putalpha(mask)
    out = io.BytesIO()
    image.save(out, "WEBP", quality=quality, alpha_quality=90, method=6, exact=True)
    data = base64.b64encode(out.getvalue()).decode()
    x, y, width, height = map(num, box)
    return f'<image x="{x}" y="{y}" width="{width}" height="{height}" preserveAspectRatio="none" href="data:image/webp;base64,{data}"/>'


class NeonWord:
    def __init__(self, text, font, width, x, baseline):
        self.font, self.raster = font, ImageFont.truetype(str(FONT_FILES[font]), 1000)
        offsets = self.kerned_offsets(text)
        ink_left, ink_top, ink_right, ink_bottom = self.ink_box(text, offsets)
        size = width / (ink_right - ink_left)
        self.x, self.y, self.baseline = x, baseline + ink_top * size, baseline
        self.width, self.height = width, (ink_bottom - ink_top) * size
        self.placed = [(c, x + (offset - ink_left) * size, baseline, size) for c, offset in zip(text, offsets)]
        paths = [text_path(*glyph, font) for glyph in self.placed]
        self.letters = {i: path for i, path in enumerate(paths) if path}

    def kerned_offsets(self, text):
        length, x, offsets = self.raster.getlength, 0, []
        for i, c in enumerate(text):
            if i:
                x += (length(text[i - 1:i + 1]) - length(text[i - 1]) - length(c)) / 1000
            offsets.append(x)
            x += text_width(c, 1, self.font)
        return offsets

    def ink_box(self, text, offsets):
        size, x, y = 200, 100, 250
        canvas = Image.new("L", (round((offsets[-1] + text_width(text[-1], 1, self.font)) * size) + 200, 400), 0)
        draw, font = ImageDraw.Draw(canvas), self.raster.font_variant(size=size)
        for c, offset in zip(text, offsets):
            draw.text((x + offset * size, y), c, font=font, fill=255, anchor="ls")
        return [(edge - origin) / size for edge, origin in zip(canvas.getbbox(), (x, y, x, y))]

    def rings(self):
        return [glyph_rings(*glyph, self.font) for glyph in self.placed]

    def mask(self, i, box, scale):
        c, x, y, size = self.placed[i]
        left, top, width, height = box
        image = Image.new("L", (math.ceil(width * scale), math.ceil(height * scale)), 0)
        font = self.raster.font_variant(size=size * scale)
        ImageDraw.Draw(image).text(((x - left) * scale, (y - top) * scale), c, font=font, fill=255, anchor="ls")
        return image

    def frame(self, pad):
        return self.x - pad, self.y - pad, self.width + 2 * pad, self.height + 2 * pad

    def stem_width(self):
        scale, area, edge = 3, 0, 0
        for i in self.letters:
            inside = alpha(self.mask(i, self.frame(4), scale)) > .5
            area += inside.sum() / scale ** 2
            edge += ((inside[1:] != inside[:-1]).sum() + (inside[:, 1:] != inside[:, :-1]).sum()) / scale * .85
        return 2 * area / edge

    def glow(self, reach, powers, color, only=None):
        box, scale, shape = self.frame(reach * 2.6), .6, 0
        for i in self.letters if only is None else only:
            shape = np.maximum(shape, alpha(self.mask(i, box, scale)))
        image, dark = Image.fromarray((shape * 255).astype("uint8")), 1
        for spread, power in zip((.12, .42, 1.05), powers):
            dark = dark * (1 - alpha(image, max(.6, spread * reach * scale)) * power)
        return webp_image(1 - dark, color, box, 65)

    def core(self, color, low, gain):
        stem, box, scale, light = self.stem_width(), self.frame(4), 2, 0
        for i in self.letters:
            mask = self.mask(i, box, scale)
            depth = alpha(mask, stem * scale * .3)
            inside = depth[depth > .5]
            peak = max(np.quantile(inside, .97), low + .05) if inside.size else 1
            t = np.clip((depth - low * peak) / (peak - low * peak), 0, 1)
            light = np.maximum(light, t * t * (3 - 2 * t) * alpha(mask))
        return webp_image(light * gain, color, box, 80)
