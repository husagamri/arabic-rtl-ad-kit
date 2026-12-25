#!/usr/bin/env python3
"""Build an Arabic RTL Instagram carousel (1080x1350, 4:5) from a JSON config.

The hard part of Arabic social graphics is not the layout, it is the
text: Arabic words must be shaped and laid out right-to-left, while
Latin words (brand names, "SPF 50") stay left-to-right inside the same
line. This module does that with Pillow + raqm: it splits each line
into Arabic and Latin runs, measures each run with the right direction,
and draws the runs right-to-left so mixed text reads correctly.

Everything brand-specific lives in the config file, not in this code:
colours, fonts, copy, product image, logo and QR links. See
``examples/example-config.json`` for a complete example.

Slide types (each entry in the config's ``slides`` list):
    hero     photo across the top, headline + sublines below it
    benefit  solid background, one big headline + subline
    packshot product cutout centred, headline + bullet lines
    tagline  solid background, one centred line
    cta      headline + a strip of QR codes (links from the config)

Fonts are NOT bundled: supply your own Arabic font (headline) and
body font. Free options that work with raqm: Alexandria, Tajawal and
Noto Naskh Arabic (Google Fonts). Pillow must be built with raqm
support, otherwise Arabic letters will not join. Check with:
    python -c "from PIL import features; print(features.check('raqm'))"

Usage:
    python -m src.carousel --config examples/example-config.json --out output/
"""
import argparse
import json
import os
import re
import sys

from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H = 1080, 1350

AR_RE = re.compile(r"[\u0600-\u06FF\u0750-\u077F\u08A0-\u08FF]")
SPACE = 14


class Fonts:
    """Headline / body / Latin fonts loaded from paths in the config."""

    def __init__(self, headline_path, body_path, latin_path=None):
        self.headline_path = headline_path
        self.body_path = body_path
        self.latin_path = latin_path or body_path

    def headline(self, size):
        font = ImageFont.truetype(
            self.headline_path, size, layout_engine=ImageFont.Layout.RAQM)
        try:
            # Variable fonts (e.g. Alexandria): request the Black weight.
            font.set_variation_by_axes([900])
        except Exception:
            pass
        return font

    def body(self, size):
        return ImageFont.truetype(
            self.body_path, size, layout_engine=ImageFont.Layout.RAQM)

    def latin(self, size, bold=False):
        font = ImageFont.truetype(
            self.latin_path, size, layout_engine=ImageFont.Layout.RAQM)
        try:
            font.set_variation_by_axes([800 if bold else 400])
        except Exception:
            pass
        return font

    def word_font(self, word, size, bold=False):
        if AR_RE.search(word):
            return (self.headline(size) if bold else self.body(size)), True
        return self.latin(size, bold=bold), False


def rtl_text(draw, y, text, size, fill, fonts, bold=False,
             max_w=W - 120, center_x=W // 2, line_height=1.6):
    """Draw mixed Arabic/Latin text RTL, centred on *center_x*, wrapping
    by words. Returns the y position after the last line."""
    words = text.split()

    def runs_of(ws):
        runs = []
        for word in ws:
            font, is_ar = fonts.word_font(word, size, bold)
            if runs and runs[-1][1] == is_ar:
                runs[-1][0].append(word)
            else:
                runs.append([[word], is_ar, 0])
        for run in runs:
            font = fonts.word_font(run[0][0], size, bold)[0]
            run[2] = draw.textlength(
                " ".join(run[0]), font=font,
                direction="rtl" if run[1] else "ltr",
                language="ar" if run[1] else "en")
        return runs

    def runs_width(runs):
        return sum(r[2] for r in runs) + SPACE * (len(runs) - 1)

    lines, current = [], []
    for word in words:
        trial = current + [word]
        if current and runs_width(runs_of(trial)) > max_w:
            lines.append(current)
            current = [word]
        else:
            current = trial
    if current:
        lines.append(current)

    for line in lines:
        runs = runs_of(line)
        total = runs_width(runs)
        right = center_x + total // 2
        for words_in_run, is_ar, run_w in runs:
            font = fonts.word_font(words_in_run[0], size, bold)[0]
            draw.text((right, y), " ".join(words_in_run), font=font,
                      fill=fill, anchor="ra",
                      direction="rtl" if is_ar else "ltr",
                      language="ar" if is_ar else "en")
            right -= run_w + SPACE
        y += int(size * line_height)
    return y


def cover(img, w, h, focus_y=0.5):
    """Scale *img* to cover w x h, cropping vertically around *focus_y*."""
    scale = max(w / img.width, h / img.height)
    resized = img.resize((int(img.width * scale), int(img.height * scale)),
                         Image.LANCZOS)
    out = Image.new("RGB", (w, h), (245, 239, 230))
    x = (w - resized.width) // 2
    y = int((h - resized.height) * focus_y)
    y = max(min(y, 0), h - resized.height)
    out.paste(resized, (x, y))
    return out


def paste_with_shadow(canvas, img, cx, y, shadow=True):
    """Paste a transparent cutout centred at *cx*, *y*, with a soft shadow."""
    if shadow:
        sh = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
        sd = ImageDraw.Draw(sh)
        sd.ellipse([cx - img.width // 2 - 10, y + img.height - 18,
                    cx + img.width // 2 + 10, y + img.height + 14],
                   fill=(0, 0, 0, 55))
        sh = sh.filter(ImageFilter.GaussianBlur(8))
        canvas.paste(sh, (0, 0), sh)
    canvas.paste(img, (cx - img.width // 2, y), img)


def logo_top_left(canvas, logo_path, size=190, xy=(28, 28)):
    """Brand logo in a white disc at the top-left. Skipped if no logo."""
    if not logo_path or not os.path.exists(logo_path):
        return
    disc_size = size + 24
    circle = Image.new("RGBA", (disc_size, disc_size), (0, 0, 0, 0))
    ImageDraw.Draw(circle).ellipse(
        [0, 0, disc_size - 1, disc_size - 1], fill=(255, 255, 255, 235))
    canvas.paste(circle, xy, circle)
    logo = Image.open(logo_path).convert("RGBA").resize(
        (size, size), Image.LANCZOS)
    canvas.paste(logo, (xy[0] + 12, xy[1] + 12), logo)


def make_qr_strip(items, card=150, qr_px=96, margin=24, border=(176, 141, 87),
                  fonts=None, label_size=22):
    """A row of small QR codes in one strip, for the bottom of a slide.

    Each item is ``{"url": ..., "label": ...}``. The QRs are generated
    natively at a small module size (box_size=3) and never downscaled:
    downscaling blurs the modules and phones stop reading them.
    Error correction H leaves room for a centre logo if you add one.
    Labels are drawn with the Latin font for Latin text and the body
    font for Arabic text — an Arabic-only font has no Latin glyphs,
    so using one font for both renders boxes. Returns a transparent
    image of the strip.
    """
    import qrcode

    cell = card
    pad, gap, label_h = 18, 14, 30
    strip_w = pad * 2 + cell * len(items) + gap * (len(items) - 1)
    strip_h = pad * 2 + cell + label_h
    strip = Image.new("RGBA", (strip_w, strip_h), (0, 0, 0, 0))
    shadow = Image.new("RGBA", (strip_w, strip_h), (0, 0, 0, 0))
    ImageDraw.Draw(shadow).rounded_rectangle(
        [4, 6, strip_w - 1, strip_h - 1], radius=24, fill=(0, 0, 0, 55))
    shadow = shadow.filter(ImageFilter.GaussianBlur(5))
    strip.alpha_composite(shadow)
    draw = ImageDraw.Draw(strip)
    draw.rounded_rectangle([0, 0, strip_w - 1, strip_h - 3], radius=24,
                           fill=(255, 255, 255, 255), outline=border, width=3)
    x = pad
    for item in items:
        qr = qrcode.QRCode(error_correction=qrcode.constants.ERROR_CORRECT_H,
                           box_size=3, border=2)
        qr.add_data(item["url"])
        qr.make(fit=True)
        qr_img = qr.make_image(fill_color="black",
                               back_color="white").convert("RGBA")
        strip.paste(qr_img, (x + (cell - qr_img.width) // 2,
                             pad + (cell - qr_img.height) // 2), qr_img)
        if fonts is not None and item.get("label"):
            label = item["label"]
            label_font = (fonts.body(label_size) if AR_RE.search(label)
                          else fonts.latin(label_size))
            bbox = draw.textbbox((0, 0), label, font=label_font)
            draw.text((x + (cell - (bbox[2] - bbox[0])) // 2 - bbox[0],
                       pad + cell + 4), label, font=label_font,
                      fill=(40, 40, 40))
        x += cell + gap
    return strip


def gold_rule(draw, y, width=180, colour=(176, 141, 87)):
    draw.rectangle([W // 2 - width // 2, y,
                    W // 2 + width // 2, y + 4], fill=colour)


def load_config(path):
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def build_slide(cfg, slide, fonts, out_path):
    """Build one slide from a config entry. See examples/example-config.json."""
    palette = {k: tuple(v) for k, v in cfg["palette"].items()}
    bg_name = slide.get("background", "cream")
    canvas = Image.new("RGB", (W, H), palette[bg_name])
    draw = ImageDraw.Draw(canvas)
    logo_top_left(canvas, cfg.get("logo"))
    kind = slide["type"]
    dark = palette["dark"]
    accent = palette.get("accent", palette["dark"])

    if kind == "hero":
        photo = Image.open(slide["photo"]).convert("RGB")
        canvas.paste(cover(photo, W, 660,
                           focus_y=slide.get("focus_y", 0.5)), (0, 0))
        draw = ImageDraw.Draw(canvas)
        draw.rectangle([0, 660, W, 668], fill=accent)
        y = 690
        y = rtl_text(draw, y, slide["headline"], 74, palette["black"],
                     fonts, bold=True)
        y += 8
        for line in slide.get("sublines", []):
            y = rtl_text(draw, y, line, 38, dark, fonts)
        y += 12
        gold_rule(draw, y, colour=accent)
        y += 26
        if slide.get("tagline"):
            rtl_text(draw, y, slide["tagline"], 40, accent, fonts)

    elif kind == "benefit":
        y = 300
        y = rtl_text(draw, y, slide["headline"], 100, palette["white"],
                     fonts, bold=True)
        y += 20
        if slide.get("subline"):
            y = rtl_text(draw, y, slide["subline"], 40, palette["white"],
                         fonts)
        if slide.get("product"):
            cut = Image.open(slide["product"]).convert("RGBA")
            cut.thumbnail((280, 500), Image.LANCZOS)
            paste_with_shadow(canvas, cut, W // 2, 860)

    elif kind == "packshot":
        cut = Image.open(slide["product"]).convert("RGBA")
        cut.thumbnail((560, 700), Image.LANCZOS)
        paste_with_shadow(canvas, cut, W // 2, 180)
        y = 820
        y = rtl_text(draw, y, slide["headline"], 64, dark, fonts, bold=True)
        y += 10
        gold_rule(draw, y, colour=accent)
        y += 28
        for line in slide.get("bullets", []):
            y = rtl_text(draw, y, line, 38, dark, fonts)

    elif kind == "tagline":
        y = 380
        rtl_text(draw, y, slide["headline"], 76, palette["white"],
                 fonts, bold=True)
        y += 100
        gold_rule(draw, y, colour=accent)
        if slide.get("product"):
            cut = Image.open(slide["product"]).convert("RGBA")
            cut.thumbnail((260, 450), Image.LANCZOS)
            paste_with_shadow(canvas, cut, W // 2, 780)

    elif kind == "cta":
        y = 280
        y = rtl_text(draw, y, slide["headline"], 84, palette["black"],
                     fonts, bold=True)
        y += 10
        if slide.get("subline"):
            y = rtl_text(draw, y, slide["subline"], 38, accent, fonts)
        y += 20
        gold_rule(draw, y, colour=accent)
        items = cfg.get("qr_links", [])
        if items:
            strip = make_qr_strip(items, fonts=fonts)
            canvas.paste(strip, ((W - strip.width) // 2, 700), strip)
        if slide.get("footer"):
            rtl_text(draw, 1140, slide["footer"], 34, dark, fonts)
    else:
        raise ValueError(f"Unknown slide type: {kind!r}")

    # Optional QR strip at the bottom of any slide.
    if slide.get("qr_strip") and cfg.get("qr_links"):
        strip = make_qr_strip(cfg["qr_links"], card=130, qr_px=96,
                              fonts=fonts, label_size=20)
        canvas.paste(strip, (W - 24 - strip.width, H - 24 - strip.height),
                     strip)

    canvas.save(out_path)
    print(f"saved {out_path}")


def build(config_path, out_dir):
    cfg = load_config(config_path)
    fonts = Fonts(cfg["fonts"]["headline"], cfg["fonts"]["body"],
                  cfg["fonts"].get("latin"))
    os.makedirs(out_dir, exist_ok=True)
    for i, slide in enumerate(cfg["slides"], start=1):
        name = slide.get("name", f"slide-{i:02d}")
        build_slide(cfg, slide, fonts,
                    os.path.join(out_dir, f"{i:02d}-{name}.png"))
    print(f"done: {len(cfg['slides'])} slides in {out_dir}")


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Build an Arabic RTL Instagram carousel from a config.")
    parser.add_argument("--config", required=True,
                        help="JSON config, e.g. examples/example-config.json")
    parser.add_argument("--out", required=True,
                        help="Output directory for the PNG slides")
    args = parser.parse_args(argv)
    build(args.config, args.out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
